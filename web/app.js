let MODELO = null;

const $ = (id) => document.getElementById(id);
const ARCO_TOTAL = 277;

function normalizar(s) {
  return s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
}

function tokenizar(texto) {
  return normalizar(texto).match(/[a-z0-9$]+/g) || [];
}

function aplicarRegras(texto) {
  const hits = [];
  const spans = [];
  for (const regra of MODELO.rules) {
    const evidencias = [];
    for (const padrao of regra.patterns) {
      let re;
      try { re = new RegExp(padrao, "gi"); } catch { continue; }
      let m;
      while ((m = re.exec(texto)) !== null) {
        evidencias.push(m[0]);
        spans.push({ start: m.index, end: m.index + m[0].length });
        if (m.index === re.lastIndex) re.lastIndex++;
      }
    }
    if (evidencias.length) hits.push({ regra, evidencias: [...new Set(evidencias)] });
  }
  const score = Math.min(100, hits.reduce((s, h) => s + h.regra.weight, 0));
  return { hits, spans, score };
}

function pontuarNB(texto) {
  const nb = MODELO.nb;
  let lg = nb.prior.golpe, ll = nb.prior.legitima;
  for (const tok of tokenizar(texto)) {
    const t = nb.tokens[tok];
    if (t) { lg += t.golpe; ll += t.legitima; }
  }
  const max = Math.max(lg, ll);
  const eg = Math.exp(lg - max), el = Math.exp(ll - max);
  return eg / (eg + el);
}

function destacar(texto, spans) {
  const ordenados = spans.sort((a, b) => a.start - b.start);
  const merged = [];
  for (const s of ordenados) {
    const last = merged[merged.length - 1];
    if (last && s.start <= last.end) last.end = Math.max(last.end, s.end);
    else merged.push({ ...s });
  }
  let html = "", pos = 0;
  const esc = (t) => t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  for (const s of merged) {
    html += esc(texto.slice(pos, s.start)) + "<mark>" + esc(texto.slice(s.start, s.end)) + "</mark>";
    pos = s.end;
  }
  return html + esc(texto.slice(pos));
}

function faixaDe(score) {
  const t = MODELO.thresholds;
  if (score >= t.critico) return { nome: "crítico", classe: "critico", cor: "#dc2626" };
  if (score >= t.alto) return { nome: "alto", classe: "alto", cor: "#ea580c" };
  if (score >= t.moderado) return { nome: "moderado", classe: "moderado", cor: "#d97706" };
  return { nome: "baixo", classe: "baixo", cor: "#0e7c4a" };
}

function orientacoes(faixa, hits) {
  const base = {
    baixo: ["Nenhum sinal forte foi encontrado, mas isso não prova que a vaga é verdadeira.",
      "Confirme a vaga no site oficial da empresa, procurado por você — nunca pelo link da mensagem.",
      "Nunca pague nada nem passe códigos, senhas ou fotos de documento antes de uma entrevista real."],
    moderado: ["Há sinais de atenção: não envie documentos nem dados bancários por enquanto.",
      "Procure a empresa pelo site/telefone oficial e confirme se o processo existe.",
      "Desconfie de qualquer pedido de pagamento, código ou selfie."],
    alto: ["Risco alto: pare a conversa e não envie dinheiro, códigos nem documentos.",
      "Confirme a vaga apenas pelos canais oficiais da empresa, buscados por você.",
      "Guarde as mensagens e denuncie o anúncio no portal onde ele apareceu."],
    critico: ["Risco crítico: pare a conversa agora. Não pague nada e não passe códigos ou documentos.",
      "Se já pagou ou passou dados, fale com seu banco pelo canal oficial imediatamente.",
      "Guarde as conversas e registre um boletim de ocorrência (dá pra fazer online na delegacia virtual)."]
  };
  return base[faixa.classe] || base.baixo;
}

function animarNumero(el, alvo, sufixo = "") {
  const ini = performance.now(), dur = 900;
  function passo(t) {
    const p = Math.min(1, (t - ini) / dur);
    el.textContent = Math.round(alvo * (1 - Math.pow(1 - p, 3))) + sufixo;
    if (p < 1) requestAnimationFrame(passo);
  }
  requestAnimationFrame(passo);
}

function analisar() {
  const texto = $("textoVaga").value.trim();
  if (!texto || !MODELO) return;
  const { hits, spans, score: scoreRegras } = aplicarRegras(texto);
  const probNB = pontuarNB(texto);
  const blend = (MODELO && MODELO.blend) || { rule_weight: 0.5, nb_weight: 0.5 };
  const score = Math.round(Math.max(0, Math.min(100, blend.rule_weight * scoreRegras + blend.nb_weight * probNB * 100)));
  const faixa = faixaDe(score);

  animarNumero($("scoreNum"), score);
  const arco = $("gaugeArco");
  arco.style.stroke = faixa.cor;
  arco.style.strokeDashoffset = ARCO_TOTAL * (1 - score / 100);
  const badge = $("faixaBadge");
  badge.textContent = "risco " + faixa.nome;
  badge.className = "faixa " + faixa.classe;

  const confianca = 100 - score;
  const blocoConf = $("confiabilidade");
  blocoConf.hidden = false;
  animarNumero($("confiabilidadeNum"), confianca, "%");
  blocoConf.style.color = confianca >= 65 ? "#0e7c4a" : confianca >= 40 ? "#b7791f" : "#c0392b";
  $("pesoRegras").textContent = Math.round(blend.rule_weight * 100) + "%";
  $("pesoNB").textContent = Math.round(blend.nb_weight * 100) + "%";

  $("barraRegras").style.width = scoreRegras + "%";
  $("valRegras").textContent = Math.round(scoreRegras);
  $("barraNB").style.width = Math.round(probNB * 100) + "%";
  $("valNB").textContent = Math.round(probNB * 100);

  $("resultadoTexto").hidden = false;
  $("textoDestacado").innerHTML = destacar(texto, spans);

  $("cartaoVazio").hidden = true;
  $("cartaoSinais").hidden = false;
  $("contSinais").textContent = hits.length ? hits.length + (hits.length === 1 ? " sinal" : " sinais") : "";
  const lista = $("listaSinais");
  if (!hits.length) {
    lista.innerHTML = '<div class="sem-sinais">Nenhum sinal conhecido de golpe foi encontrado neste texto.</div>';
  } else {
    lista.innerHTML = hits.map(h => `
      <div class="sinal ${h.regra.severity || "media"}">
        <div class="cab"><span class="rotulo">${h.regra.label}</span><span class="peso">+${h.regra.weight} pts</span></div>
        <div class="evidencia">Evidência: ${h.evidencias.slice(0, 3).map(e => `<q>${(e.length > 60 ? e.slice(0, 60) + "…" : e).replace(/</g, "&lt;")}</q>`).join(" · ")}</div>
        ${h.regra.advice ? `<div class="conselho">${h.regra.advice}</div>` : ""}
      </div>`).join("");
  }

  $("cartaoOrientacao").hidden = false;
  $("listaOrientacao").innerHTML = orientacoes(faixa, hits).map(o => `<li>${o}</li>`).join("");
}

async function iniciar() {
  const resp = await fetch("data/model.json");
  MODELO = await resp.json();
  const m = MODELO.metrics || {};
  const pct = (v) => v != null ? Math.round(v * 100) + "%" : "—";
  $("metricasTopo").innerHTML =
    `<span class="chip">Precisão <b>${pct(m.precision)}</b></span>` +
    `<span class="chip">Recall <b>${pct(m.recall)}</b></span>` +
    `<span class="chip">${MODELO.rules.length} sinais monitorados</span>`;
  $("rodapeMetricas").textContent =
    `Modelo: regras explicáveis + Naive Bayes · precisão ${pct(m.precision)} · recall ${pct(m.recall)} · F1 ${pct(m.f1)} (avaliação em anúncios rotulados)`;

  const exGolpe = (MODELO.examples || []).find(e => e.expected === "golpe");
  const exLeg = (MODELO.examples || []).find(e => e.expected === "legitima");
  $("btnExemploGolpe").addEventListener("click", () => { if (exGolpe) { $("textoVaga").value = exGolpe.text; analisar(); } });
  $("btnExemploLegitima").addEventListener("click", () => { if (exLeg) { $("textoVaga").value = exLeg.text; analisar(); } });
  $("btnAnalisar").addEventListener("click", analisar);
}

iniciar();
