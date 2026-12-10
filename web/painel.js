const $ = (id) => document.getElementById(id);
const inteiros = new Intl.NumberFormat("pt-BR");
const reais = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 });
const percentual = new Intl.NumberFormat("pt-BR", { style: "percent", maximumFractionDigits: 0 });
const cores = ["#07564f", "#1c6394", "#573f7b", "#926013", "#3e6478", "#ad4837"];
const titulos = {
  banco_financeira: "Banco ou financeira", telecom: "Telecomunicações",
  transporte_aereo: "Transporte aéreo", energia_saneamento: "Energia e saneamento",
  plano_saude: "Plano de saúde", seguro: "Seguro", outro: "Outro",
  provido: "Provido", parcialmente_provido: "Parcialmente provido",
  nao_provido: "Não provido", nao_conhecido: "Não conhecido",
};

async function json(rota) {
  const resposta = await fetch(`/api/${rota}`);
  if (!resposta.ok) throw new Error("Dados indisponíveis.");
  return resposta.json();
}

function barras(id, rotulos, valores, horizontal = false, completos = rotulos, formato = null) {
  const dica = { title: ([ponto]) => completos[ponto.dataIndex] };
  if (formato) dica.label = ({raw}) => formato(raw);
  return new Chart($(id), {
    type: "bar",
    data: { labels: rotulos, datasets: [{ data: valores, backgroundColor: cores, borderRadius: 4 }] },
    options: {
      responsive: true, maintainAspectRatio: false, animation: false,
      indexAxis: horizontal ? "y" : "x",
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: dica },
      },
      scales: {
        [horizontal ? "x" : "y"]: { beginAtZero: true, ticks: formato ? { callback: formato, maxTicksLimit: 3, maxRotation: 0 } : { precision: 0 } },
        [horizontal ? "y" : "x"]: { grid: { display: false }, ticks: { autoSkip: false } },
      },
    },
  });
}

async function painel() {
  const dados = await json("jurimetria");
  $("resumo-jurimetria").textContent = `${inteiros.format(dados.n)} ementas · ${dados.modelo}`;
  $("graficos-jurimetria").hidden = false;
  const setor = ({segmento}) => titulos[segmento] ?? segmento;
  barras("grafico-segmentos", dados.por_segmento.map(setor), dados.por_segmento.map(({n}) => n), true);
  // Mediana, nunca a média: um valor absurdo do aluno (R$ 10 milhões) leva a média de energia a R$ 183 mil.
  const comValor = dados.por_segmento.filter(({valor_mediano}) => valor_mediano !== null);
  barras("grafico-medianas", comValor.map(setor), comValor.map(({valor_mediano}) => valor_mediano),
    true, undefined, reais.format);
  const comTaxa = dados.por_segmento.filter(({taxa_dano_reconhecido}) => taxa_dano_reconhecido !== null);
  barras("grafico-danos", comTaxa.map(setor), comTaxa.map(({taxa_dano_reconhecido}) => taxa_dano_reconhecido),
    true, undefined, percentual.format);
  const resultados = Object.entries(dados.por_resultado);
  barras("grafico-resultados", resultados.map(([nome]) => titulos[nome] ?? nome),
    resultados.map(([, n]) => n), true);
  barras("grafico-valores", dados.valores.map(({faixa}) => faixa), dados.valores.map(({n}) => n), true);
  const orgaos = dados.por_orgao.slice(0, 5);
  barras("grafico-orgaos", orgaos.map(({orgao}) => orgao.replace(" de Direito Privado", " Dir. Privado")),
    orgaos.map(({n}) => n), true, orgaos.map(({orgao}) => orgao));
}

async function curva() {
  const dados = await json("metricas");
  const modelos = ["base", "0050-saida", "0150-saida", "0400-saida"];
  const series = [["gabarito", "Acerto", cores[0]], ["professor", "Fidelidade", cores[1]]].map(
    ([ref, label, borderColor]) => ({
      label, borderColor, backgroundColor: borderColor,
      data: modelos.map((modelo, i) => {
        const linha = dados.find((d) => d.modelo_id === `aluno-q05-${modelo}` && d.tipo_referencia === ref);
        return { x: [0, 50, 150, 400][i], y: linha ? Number(linha.media_macro) * 100 : null };
      }),
    }),
  );
  if (series.every(({data}) => data.every(({y}) => y === null))) throw new Error("Sem métricas.");
  new Chart($("grafico-curva"), {
    type: "line", data: { datasets: series },
    options: { responsive: true, maintainAspectRatio: false, animation: false,
      scales: { x: { type: "linear", title: { display: true, text: "Consultas ao professor" } },
        y: { min: 0, max: 100, ticks: { callback: (valor) => `${valor}%` } } },
    },
  });
}

const carregar = { jurimetria: [painel, "erro-jurimetria"], "como-funciona": [curva, "erro-curva"] };
const abertas = new Set();
function selecionar() {
  const rota = location.hash.slice(1);
  const pagina = ["extrator", "lote", "jurimetria", "como-funciona"].includes(rota) ? rota : "extrator";
  document.querySelectorAll("[data-pagina]").forEach((secao) => { secao.hidden = secao.id !== pagina; });
  document.querySelectorAll("[data-aba]").forEach((link) => {
    if (link.dataset.aba === pagina) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
  if (!carregar[pagina] || abertas.has(pagina)) return;
  abertas.add(pagina);
  const [acao, erro] = carregar[pagina];
  $(erro).hidden = true;
  acao().catch(() => {
    abertas.delete(pagina);
    $(erro).textContent = "Os dados deste painel estão indisponíveis.";
    $(erro).hidden = false;
  });
}
window.addEventListener("hashchange", selecionar);
selecionar();

$("form-lote").addEventListener("submit", (evento) => {
  evento.preventDefault();
  const form = evento.currentTarget;
  const botao = form.querySelector("button");
  const progresso = $("progresso-lote");
  const estado = $("estado-lote");
  const baixar = $("baixar-lote");
  if (baixar.hasAttribute("href")) URL.revokeObjectURL(baixar.href);
  baixar.removeAttribute("href");
  baixar.hidden = true;
  botao.disabled = true;
  estado.hidden = false;
  estado.textContent = "Enviando CSV…";
  progresso.hidden = false;
  progresso.value = 0;
  const pedido = new XMLHttpRequest();
  pedido.open("POST", "/api/lote");
  pedido.responseType = "blob";
  pedido.upload.onprogress = ({lengthComputable, loaded, total}) => {
    if (lengthComputable) progresso.value = 100 * loaded / total;
  };
  pedido.upload.onload = () => {
    progresso.removeAttribute("value");
    estado.textContent = "O aluno está extraindo as ementas…";
  };
  pedido.onload = async () => {
    if (pedido.status === 200) {
      baixar.href = URL.createObjectURL(pedido.response);
      baixar.hidden = false;
      progresso.value = 100;
      estado.textContent = "Lote processado. O CSV está pronto para baixar.";
    } else {
      const dados = await pedido.response.text().then(JSON.parse).catch(() => null);
      estado.textContent = typeof dados?.detail === "string" ? dados.detail : "Falha ao processar o CSV.";
      progresso.hidden = true;
    }
  };
  pedido.onerror = () => {
    estado.textContent = "Não foi possível conectar à API.";
    progresso.hidden = true;
  };
  pedido.onloadend = () => { botao.disabled = false; };
  pedido.send(new FormData(form));
});
