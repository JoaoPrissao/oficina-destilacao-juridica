"""Treino do aluno com LoRA e previsões (tarefa B2). Roda em GPU (Colab ou PC) ou em CPU, devagar.

No PC: `python -m destila.aluno.treino` (adaptadores em `modelos/`, fora do git). No Colab, o
notebook `notebooks/b_treino_aluno.ipynb` chama `executar`. Laço de treino próprio, com
transformers e peft, para não depender de mudanças de API de bibliotecas de mais alto nível.
torch, transformers e peft são importados dentro das funções: os testes não precisam deles.
"""

from __future__ import annotations

import json
import random
import statistics
import time
from collections.abc import Callable, Sequence
from pathlib import Path

from destila.aluno.exemplos import (
    MODELO_BASE_ID,
    ORCAMENTOS,
    documentos_de_teste,
    exemplos_de_treino,
    gravar_listas,
    gravar_predicoes,
    ler_jsonl,
    modelo_id,
    orcamentos,
    ordem_do_pool,
    predicao,
)
from destila.contrato import Documento, RotuloProfessor
from destila.professor.prompt import montar_prompt

MODELO_BASE = "Qwen/Qwen2.5-0.5B-Instruct"
ALVOS_LORA = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]


def dispositivo() -> str:
    import torch

    return "cuda" if torch.cuda.is_available() else "cpu"


def carregar(adaptador: str | Path | None = None, base: str = MODELO_BASE):
    """Tokenizador e modelo em float32 (a T4 não tem bf16; o fp16 entra só no autocast)."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(base)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    try:
        modelo = AutoModelForCausalLM.from_pretrained(base, dtype=torch.float32)
    except TypeError:  # transformers mais antigo
        modelo = AutoModelForCausalLM.from_pretrained(base, torch_dtype=torch.float32)
    modelo.to(dispositivo())
    if adaptador is not None:
        from peft import PeftModel

        modelo = PeftModel.from_pretrained(modelo, str(adaptador))
    modelo.eval()
    return tok, modelo


def texto_chat(tok, prompt: str, resposta: str | None = None) -> str:
    mensagens = [{"role": "user", "content": prompt}]
    if resposta is None:
        return tok.apply_chat_template(mensagens, tokenize=False, add_generation_prompt=True)
    mensagens.append({"role": "assistant", "content": resposta})
    return tok.apply_chat_template(mensagens, tokenize=False)


def tokenizar(tok, prompt: str, resposta: str, max_tokens: int = 2048) -> tuple[list, list]:
    """ids e rótulos; o prompt fica com -100 para a perda contar só a resposta."""
    so_prompt = texto_chat(tok, prompt)
    completo = texto_chat(tok, prompt, resposta)
    if not completo.startswith(so_prompt):
        raise ValueError("o modelo de chat mudou o começo da conversa")
    ids_prompt = tok(so_prompt, add_special_tokens=False)["input_ids"]
    ids = tok(completo, add_special_tokens=False)["input_ids"]
    rotulos = [-100] * len(ids_prompt) + ids[len(ids_prompt) :]
    return ids[-max_tokens:], rotulos[-max_tokens:]


def _colar(lote: Sequence[tuple[list, list]], pad_id: int, aparelho: str):
    """Junta um lote com padding à esquerda: assim a resposta fica sempre no fim da sequência."""
    import torch

    maior = max(len(ids) for ids, _ in lote)
    ids = [[pad_id] * (maior - len(x)) + x for x, _ in lote]
    atencao = torch.tensor(
        [[0] * (maior - len(x)) + [1] * len(x) for x, _ in lote], device=aparelho
    )
    rotulos = [[-100] * (maior - len(r)) + r for _, r in lote]
    tamanho_resposta = max(sum(v != -100 for v in r) for _, r in lote)
    posicoes = (atencao.cumsum(-1) - 1).clamp(min=0)
    return (
        torch.tensor(ids, device=aparelho),
        atencao,
        posicoes,
        torch.tensor(rotulos, device=aparelho),
        tamanho_resposta,
    )


def _perda(modelo, ids, atencao, posicoes, rotulos, k: int):
    """Perda só nos k tokens da resposta, calculando os logits só dessas posições.

    Calcular os logits da sequência inteira (vocabulário de 151 mil tokens) gasta memória à toa.
    """
    import torch.nn.functional as F

    entrada = {"input_ids": ids, "attention_mask": atencao, "position_ids": posicoes}
    try:
        logits = modelo(**entrada, logits_to_keep=k + 1).logits
    except TypeError:  # transformers mais antigo
        logits = modelo(**entrada).logits[:, -(k + 1) :]
    previsto = logits[:, :-1].float()
    alvo = rotulos[:, -k:]
    return F.cross_entropy(
        previsto.reshape(-1, previsto.size(-1)), alvo.reshape(-1), ignore_index=-100
    )


def treinar(
    exemplos: Sequence[tuple[str, str]],
    saida: Path,
    epocas: int = 3,
    taxa: float = 2e-4,
    lote: int = 2,
    acumular: int = 4,
    semente: int = 42,
    base: str = MODELO_BASE,
    log: Callable[[str], None] = print,
) -> dict:
    """Treina um adaptador LoRA a partir do modelo base e salva em `saida`."""
    import torch
    from peft import LoraConfig, get_peft_model

    torch.manual_seed(semente)
    tok, modelo = carregar(base=base)
    aparelho = dispositivo()
    modelo.config.use_cache = False
    modelo.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    modelo = get_peft_model(
        modelo,
        LoraConfig(
            r=16, lora_alpha=32, lora_dropout=0.05, target_modules=ALVOS_LORA, task_type="CAUSAL_LM"
        ),
    )
    modelo.train()
    dados = [tokenizar(tok, prompt, resposta) for prompt, resposta in exemplos]
    otimizador = torch.optim.AdamW([p for p in modelo.parameters() if p.requires_grad], lr=taxa)
    amp = aparelho == "cuda"
    escala = torch.amp.GradScaler("cuda", enabled=amp)

    inicio = time.perf_counter()
    perdas_epoca: list[float] = []
    for epoca in range(epocas):
        ordem = list(range(len(dados)))
        random.Random(semente + epoca).shuffle(ordem)
        perdas_epoca = []
        lotes = [ordem[i : i + lote] for i in range(0, len(ordem), lote)]
        for passo, indices in enumerate(lotes, start=1):
            ids, atencao, posicoes, rotulos, k = _colar(
                [dados[i] for i in indices], tok.pad_token_id, aparelho
            )
            with torch.autocast(device_type="cuda", dtype=torch.float16, enabled=amp):
                perda = _perda(modelo, ids, atencao, posicoes, rotulos, k)
            escala.scale(perda / acumular).backward()
            perdas_epoca.append(perda.item())
            if passo % acumular == 0 or passo == len(lotes):
                escala.step(otimizador)
                escala.update()
                otimizador.zero_grad(set_to_none=True)
        log(f"  época {epoca + 1}/{epocas}: perda média {statistics.mean(perdas_epoca):.4f}")

    saida.mkdir(parents=True, exist_ok=True)
    modelo.save_pretrained(str(saida))
    tok.save_pretrained(str(saida))
    resumo = {
        "exemplos": len(dados),
        "epocas": epocas,
        "perda_final": round(statistics.mean(perdas_epoca), 4),
        "minutos": round((time.perf_counter() - inicio) / 60, 1),
    }
    (saida / "treino.json").write_text(json.dumps(resumo, indent=2), encoding="utf-8")
    del modelo, otimizador
    liberar()
    return resumo


def prever(
    tok, modelo, prompts: Sequence[str], max_novos: int = 96, lote: int = 8
) -> list[tuple[str, float]]:
    """Geração gulosa em lotes. Devolve (texto, segundos por documento)."""
    import torch

    aparelho = dispositivo()
    resultados: list[tuple[str, float]] = []
    for i in range(0, len(prompts), lote):
        textos = [texto_chat(tok, p) for p in prompts[i : i + lote]]
        entrada = tok(textos, return_tensors="pt", padding=True, add_special_tokens=False)
        entrada = entrada.to(aparelho)
        inicio = time.perf_counter()
        with (
            torch.no_grad(),
            torch.autocast(device_type="cuda", dtype=torch.float16, enabled=aparelho == "cuda"),
        ):
            saida = modelo.generate(
                **entrada,
                max_new_tokens=max_novos,
                do_sample=False,
                temperature=None,
                top_p=None,
                top_k=None,
                pad_token_id=tok.pad_token_id,
            )
        por_doc = (time.perf_counter() - inicio) / len(textos)
        novos = saida[:, entrada["input_ids"].shape[1] :]
        resultados += [(tok.decode(n, skip_special_tokens=True).strip(), por_doc) for n in novos]
    return resultados


def liberar() -> None:
    """Devolve a memória depois de `del modelo` (na GPU, o Colab tem pouca)."""
    import gc

    import torch

    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


def _prever_e_gravar(
    tok, modelo, docs: list[Documento], nome: str, caminho: Path, log: Callable[[str], None]
) -> None:
    saidas = prever(tok, modelo, [montar_prompt(d.texto) for d in docs])
    predicoes = [predicao(d.doc_id, nome, s, t) for d, (s, t) in zip(docs, saidas, strict=True)]
    gravar_predicoes(predicoes, caminho)
    validos = sum(p.json_valido for p in predicoes)
    log(f"  {nome}: {len(predicoes)} previsões, JSON válido em {validos}")


def executar(
    documentos: list[Documento],
    rotulos: list[RotuloProfessor],
    repo: Path,
    pasta_modelos: Path,
    tamanhos: Sequence[int] = ORCAMENTOS,
    epocas: int = 3,
    limite_teste: int | None = None,
    log: Callable[[str], None] = print,
) -> dict:
    """Tudo da B2: listas de treino, previsões do base, treino de cada orçamento e previsões.

    Pode rodar de novo depois de uma queda do Colab: adaptador já salvo não é treinado de novo e
    arquivo de previsões já gravado não é refeito.
    """
    conjuntos = orcamentos(ordem_do_pool(documentos, rotulos), tamanhos)
    gravar_listas(conjuntos, repo / "data" / "processed")
    teste = documentos_de_teste(documentos)[:limite_teste]
    pasta_pred = repo / "data" / "processed" / "predicoes"
    resumo: dict = {}

    caminho = pasta_pred / f"{MODELO_BASE_ID}.jsonl"
    if not caminho.exists():
        log(f"{MODELO_BASE_ID}: prevendo")
        tok, modelo = carregar()
        _prever_e_gravar(tok, modelo, teste, MODELO_BASE_ID, caminho, log)
        del modelo
        liberar()

    for n, ids in conjuntos.items():
        nome = modelo_id(n)
        adaptador = pasta_modelos / nome
        if not (adaptador / "adapter_config.json").exists():
            log(f"{nome}: treinando com {len(ids)} exemplos")
            treinar(exemplos_de_treino(ids, documentos, rotulos), adaptador, epocas=epocas, log=log)
        caminho = pasta_pred / f"{nome}.jsonl"
        if not caminho.exists():
            log(f"{nome}: prevendo")
            tok, modelo = carregar(adaptador)
            _prever_e_gravar(tok, modelo, teste, nome, caminho, log)
            del modelo
            liberar()

    for n in conjuntos:
        arquivo = pasta_modelos / modelo_id(n) / "treino.json"
        if arquivo.exists():
            resumo[modelo_id(n)] = json.loads(arquivo.read_text(encoding="utf-8"))
    (repo / "data" / "processed" / "treino_resumo.json").write_text(
        json.dumps(resumo, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return resumo


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="B2: treina o aluno com 50, 150 e 400 rótulos e gera as previsões no teste."
    )
    parser.add_argument(
        "--modelos", type=Path, default=Path("modelos"), help="pasta dos adaptadores"
    )
    parser.add_argument("--orcamentos", type=int, nargs="+", default=list(ORCAMENTOS))
    parser.add_argument("--epocas", type=int, default=3)
    parser.add_argument("--limite-teste", type=int, default=None, help="só os N primeiros do teste")
    args = parser.parse_args(argv)

    repo = Path(".")
    documentos = ler_jsonl(repo / "data" / "processed" / "documentos.jsonl", Documento)
    rotulos = ler_jsonl(repo / "data" / "processed" / "rotulos_professor.jsonl", RotuloProfessor)
    print(f"{len(documentos)} documentos, {len(rotulos)} rótulos, aparelho: {dispositivo()}")
    inicio = time.perf_counter()
    resumo = executar(
        documentos,
        rotulos,
        repo,
        args.modelos,
        tamanhos=args.orcamentos,
        epocas=args.epocas,
        limite_teste=args.limite_teste,
    )
    print(json.dumps(resumo, indent=2, ensure_ascii=False))
    print(f"total: {(time.perf_counter() - inicio) / 60:.1f} min")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
