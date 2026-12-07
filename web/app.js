const obter = (id) => document.getElementById(id);
const ementa = obter("ementa");
const arquivo = obter("arquivo");
const comparar = obter("comparar");
const botao = obter("extrair");
const erro = obter("erro");

const EXEMPLO = "APELAÇÃO CÍVEL — Contrato bancário. A instituição financeira não comprovou a contratação que originou descontos no benefício da autora. Dano moral configurado. Indenização fixada em R$ 8.000,00, mantida por observar a proporcionalidade. Recurso não provido.";
const MIN_TEXTO = 50;
const MAX_ARQUIVO = 2 * 1024 * 1024;
const reais = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const decimal = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 2 });
const campos = {
  resultado: "Resultado do recurso",
  dano_moral_reconhecido: "Dano moral reconhecido",
  valor_dano_moral: "Valor da indenização",
  segmento: "Segmento da empresa",
};
const nomes = {
  provido: "Provido",
  parcialmente_provido: "Parcialmente provido",
  nao_provido: "Não provido",
  nao_conhecido: "Não conhecido",
  banco_financeira: "Banco ou financeira",
  telecom: "Telecomunicações",
  transporte_aereo: "Transporte aéreo",
  energia_saneamento: "Energia ou saneamento",
  plano_saude: "Plano de saúde",
  seguro: "Seguro",
  outro: "Outro",
};

function atualizarEntrada() {
  obter("contador").textContent = `${Array.from(ementa.value).length} caracteres`;
  const escolhido = arquivo.files[0];
  obter("arquivo-selecionado").hidden = !escolhido;
  obter("arquivo-nome").textContent = escolhido?.name ?? "";
}

function mostrarErro(mensagem = "") {
  erro.hidden = !mensagem;
  erro.textContent = mensagem;
}

async function lerSaude() {
  const estado = obter("estado");
  try {
    const resposta = await fetch("/api/saude");
    if (!resposta.ok) throw new Error("Falha na consulta");
    const dados = await resposta.json();
    estado.textContent = dados.modelo === "aluno-falso"
      ? "Modo simulado · CPU"
      : `${dados.modelo} · ${dados.aparelho.toUpperCase()}`;
    comparar.disabled = !dados.professor_disponivel;
    obter("estado-professor").textContent = dados.professor_disponivel ? "" : "Ollama indisponível";
  } catch {
    estado.textContent = "API indisponível";
    estado.dataset.estado = "erro";
    obter("estado-professor").textContent = "Disponibilidade desconhecida";
  }
}

function formatar(chave, valor) {
  if (valor == null) return "Não informado";
  if (chave === "valor_dano_moral") return reais.format(valor);
  if (chave === "dano_moral_reconhecido") return valor ? "Sim" : "Não";
  return nomes[valor] ?? valor;
}

function marcarTrechos(texto, evidencias) {
  const legenda = obter("legenda");
  const analisado = obter("texto-analisado");
  legenda.replaceChildren();
  analisado.replaceChildren();
  const caracteres = Array.from(texto);
  const marcas = [];
  for (const [chave, titulo] of Object.entries(campos)) {
    const trechos = (evidencias[chave] ?? []).filter(({ inicio, fim, trecho }) => (
      Number.isInteger(inicio) && Number.isInteger(fim) && inicio >= 0 && fim > inicio
      && fim <= caracteres.length && caracteres.slice(inicio, fim).join("") === trecho
    ));
    if (!trechos.length) continue;
    const item = document.createElement("li");
    item.dataset.evidencia = chave;
    item.textContent = titulo;
    legenda.append(item);
    marcas.push(...trechos.map((trecho) => ({ ...trecho, chave, titulo })));
  }

  marcas.sort((a, b) => a.inicio - b.inicio || b.fim - a.fim);
  let cursor = 0;
  for (const { inicio, fim, chave, titulo } of marcas) {
    if (fim <= cursor) continue;
    const comeco = Math.max(inicio, cursor);
    analisado.append(document.createTextNode(caracteres.slice(cursor, comeco).join("")));
    const marca = document.createElement("mark");
    marca.dataset.evidencia = chave;
    marca.title = titulo;
    marca.textContent = caracteres.slice(comeco, fim).join("");
    analisado.append(marca);
    cursor = fim;
  }
  analisado.append(document.createTextNode(caracteres.slice(cursor).join("")));
  obter("sem-evidencias").hidden = marcas.length > 0;
  obter("painel-evidencias").hidden = false;
}

function mostrarProfessor(resposta) {
  obter("painel-professor").hidden = !resposta;
  if (!resposta) return;
  obter("titulo-professor").textContent = `Professor · ${resposta.modelo}`;
  obter("tempo-professor").textContent = `${decimal.format(resposta.segundos)} s`;
  const grupo = obter("campos-professor");
  grupo.replaceChildren();
  for (const [chave, titulo] of Object.entries(campos)) {
    const item = document.createElement("div");
    const termo = document.createElement("dt");
    const valor = document.createElement("dd");
    termo.textContent = titulo;
    valor.textContent = resposta.campos ? formatar(chave, resposta.campos[chave]) : "—";
    item.append(termo, valor);
    grupo.append(item);
  }
}

function mostrarResultado(dados, comparacaoPedida) {
  for (const elemento of document.querySelectorAll("#campos [data-campo]")) {
    const chave = elemento.dataset.campo;
    elemento.textContent = dados.json_valido ? formatar(chave, dados.campos[chave]) : "—";
  }
  obter("instrucao-resultado").hidden = true;
  obter("tempo").textContent = `${decimal.format(dados.segundos)} s`;
  obter("tempo").hidden = false;
  const mensagens = [...dados.alertas];
  if (comparacaoPedida && !dados.professor?.campos) {
    mensagens.push("A comparação com o professor ficou indisponível.");
  }
  const lista = obter("alertas");
  lista.replaceChildren();
  for (const aviso of mensagens) {
    const item = document.createElement("li");
    item.textContent = aviso;
    lista.append(item);
  }
  obter("aviso-resultado").hidden = mensagens.length === 0;
  marcarTrechos(dados.texto_usado, dados.evidencias);
  mostrarProfessor(dados.professor);
}

obter("carregar-exemplo").addEventListener("click", () => {
  arquivo.value = "";
  ementa.value = EXEMPLO;
  mostrarErro();
  atualizarEntrada();
  ementa.focus();
});
obter("remover-arquivo").addEventListener("click", () => {
  arquivo.value = "";
  mostrarErro();
  atualizarEntrada();
  arquivo.focus();
});
arquivo.addEventListener("change", () => {
  mostrarErro();
  atualizarEntrada();
});
ementa.addEventListener("input", atualizarEntrada);

obter("form-extracao").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  mostrarErro();
  const escolhido = arquivo.files[0];
  const comparacaoPedida = comparar.checked;
  const texto = ementa.value.trim();
  if (escolhido && !/\.(txt|pdf)$/i.test(escolhido.name)) {
    mostrarErro("Envie um arquivo TXT ou PDF.");
    return;
  }
  if (escolhido && escolhido.size > MAX_ARQUIVO) {
    mostrarErro("O arquivo excede o limite de 2 MB.");
    return;
  }
  if (!escolhido && Array.from(texto).length < MIN_TEXTO) {
    mostrarErro("Informe uma ementa com pelo menos 50 caracteres.");
    return;
  }

  botao.disabled = true;
  botao.textContent = "Extraindo…";
  obter("resultado").setAttribute("aria-busy", "true");
  try {
    let resposta;
    if (escolhido) {
      const dados = new FormData();
      dados.append("arquivo", escolhido);
      dados.append("comparar_professor", String(comparacaoPedida));
      resposta = await fetch("/api/extrair/arquivo", { method: "POST", body: dados });
    } else {
      resposta = await fetch("/api/extrair", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ texto, comparar_professor: comparacaoPedida }),
      });
    }
    const dados = await resposta.json().catch(() => null);
    if (!resposta.ok || !dados) {
      throw new Error(typeof dados?.detail === "string" ? dados.detail : "A API não conseguiu extrair a ementa.");
    }
    mostrarResultado(dados, comparacaoPedida);
  } catch (falha) {
    mostrarErro(falha instanceof TypeError ? "Não foi possível conectar à API." : falha.message);
  } finally {
    botao.disabled = false;
    botao.textContent = "Extrair";
    obter("resultado").removeAttribute("aria-busy");
  }
});

atualizarEntrada();
lerSaude();
