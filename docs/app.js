let MODELO = null;

const $ = (id) => document.getElementById(id);

function normalizar(s) {
  return s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
}

function tokenizar(texto) {
  return normalizar(texto).match(/[a-z0-9$]+/g) || [];
}

function escapar(texto) {
  return String(texto)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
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
  const ordenados = [...spans].sort((a, b) => a.start - b.start);
  const merged = [];
  for (const s of ordenados) {
    const last = merged[merged.length - 1];
    if (last && s.start <= last.end) last.end = Math.max(last.end, s.end);
    else merged.push({ ...s });
  }
  let html = "", pos = 0;
  for (const s of merged) {
    html += escapar(texto.slice(pos, s.start)) + "<mark>" + escapar(texto.slice(s.start, s.end)) + "</mark>";
    pos = s.end;
  }
  return html + escapar(texto.slice(pos));
}

function faixaDe(score) {
  const t = MODELO.thresholds;
  if (score >= t.critico) return { nome: "crítico", classe: "critico" };
  if (score >= t.alto) return { nome: "alto", classe: "alto" };
  if (score >= t.moderado) return { nome: "moderado", classe: "moderado" };
  return { nome: "baixo", classe: "baixo" };
}

function orientacoes(faixa) {
  const base = {
    baixo: [
      "Confirme a vaga no site oficial da empresa, procurado por você.",
      "Não pague nada nem passe códigos ou documentos antes de uma entrevista real."
    ],
    moderado: [
      "Não envie documentos ou dados bancários por enquanto.",
      "Confirme se o processo existe pelo canal oficial da empresa."
    ],
    alto: [
      "Pare a conversa e não envie dinheiro, códigos ou documentos.",
      "Guarde as mensagens e confirme a vaga apenas pelo canal oficial."
    ],
    critico: [
      "Pare agora: não pague nada e não passe códigos ou documentos.",
      "Se já pagou ou passou dados, fale com seu banco e registre um boletim de ocorrência."
    ]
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

function textoConfianca(faixa) {
  if (faixa.classe === "baixo") {
    return "Nenhum sinal forte apareceu. Ainda assim, confirme a vaga no canal oficial da empresa.";
  }
  if (faixa.classe === "moderado") {
    return "Há sinais de atenção. Não envie documentos antes de confirmar a empresa.";
  }
  return "Não responda sem confirmar a empresa por um canal oficial.";
}

function analisar() {
  const texto = $("textoVaga").value.trim();
  if (!texto || !MODELO) return;

  const { hits, spans, score: scoreRegras } = aplicarRegras(texto);
  const probNB = pontuarNB(texto);
  const blend = MODELO.blend || { rule_weight: 0.5, nb_weight: 0.5 };
  const score = Math.round(Math.max(0, Math.min(100,
    blend.rule_weight * scoreRegras + blend.nb_weight * probNB * 100)));
  const faixa = faixaDe(score);
  const confianca = 100 - score;

  document.body.dataset.estado = "resultado";
  document.body.dataset.faixa = faixa.classe;

  $("heroKicker").textContent = "Resultado da verificação";
  if (score >= MODELO.thresholds.alto) {
    $("heroTitulo").innerHTML = `${score}% de cara<br>de <span>golpe</span>.`;
  } else if (score >= MODELO.thresholds.moderado) {
    $("heroTitulo").innerHTML = `Sinais de <span>atenção</span><br>nesta vaga.`;
  } else {
    $("heroTitulo").innerHTML = `Nenhum sinal forte<br>de <span>golpe</span>.`;
  }
  $("heroResumo").textContent = hits.length
    ? `${hits.length} ${hits.length === 1 ? "sinal encontrado" : "sinais encontrados"}. Veja as evidências destacadas e o próximo passo.`
    : "O texto não acendeu os sinais monitorados. Ainda confirme a empresa por um canal oficial.";

  animarNumero($("confiabilidadeNum"), confianca, "%");
  $("confiabilidadeTexto").textContent = textoConfianca(faixa);
  $("faixaBadge").textContent = "risco " + faixa.nome;

  const pin = $("espectroPin");
  pin.hidden = false;
  pin.style.left = score + "%";

  animarNumero($("scoreNum"), score);
  $("componentesTexto").textContent = `sinais ${Math.round(scoreRegras)} · linguagem ${Math.round(probNB * 100)}`;

  $("resultadoTexto").hidden = false;
  $("textoDestacado").innerHTML = destacar(texto, spans);

  $("estadoInicial").hidden = true;
  $("cartaoSinais").hidden = false;
  $("contSinais").textContent = hits.length
    ? hits.length + (hits.length === 1 ? " sinal" : " sinais")
    : "nenhum";
  $("listaSinais").innerHTML = hits.length
    ? hits.map(h => `
      <div class="sinal">
        <div class="sinal-cab">
          <strong>${escapar(h.regra.label)}</strong>
          <span class="peso">+${h.regra.weight} pts</span>
        </div>
        <div class="evidencia">Evidência: ${h.evidencias.slice(0, 2).map(e => `<q>${escapar(e.length > 72 ? e.slice(0, 72) + "…" : e)}</q>`).join(" · ")}</div>
      </div>`).join("")
    : '<div class="sem-sinais">Nenhum sinal conhecido de golpe foi encontrado neste texto.</div>';

  $("cartaoOrientacao").hidden = false;
  $("listaOrientacao").innerHTML = orientacoes(faixa).map(o => `<li>${escapar(o)}</li>`).join("");
}

async function iniciar() {
  try {
    const resp = await fetch("data/model.json");
    if (!resp.ok) throw new Error("modelo indisponível");
    MODELO = await resp.json();
  } catch {
    $("rodapeMetricas").textContent = "Não foi possível carregar o modelo de verificação. Recarregue a página para tentar novamente.";
    return;
  }

  const m = MODELO.metrics || {};
  const pct = (v) => v != null ? Math.round(v * 100) + "%" : "—";
  $("rodapeMetricas").textContent =
    `Precisão e recall de ${pct(m.precision)} em benchmark sintético rotulado (72 anúncios) · 54 testes automatizados · apoio de triagem: ausência de sinais não prova legitimidade.`;

  const exGolpe = (MODELO.examples || []).find(e => e.expected === "golpe");
  const exLeg = (MODELO.examples || []).find(e => e.expected === "legitima");
  $("btnExemploGolpe").addEventListener("click", () => { if (exGolpe) { $("textoVaga").value = exGolpe.text; analisar(); } });
  $("btnExemploLegitima").addEventListener("click", () => { if (exLeg) { $("textoVaga").value = exLeg.text; analisar(); } });
  $("btnAnalisar").addEventListener("click", analisar);
  $("btnAnalisar").disabled = false;
  $("btnExemploGolpe").disabled = false;
  $("btnExemploLegitima").disabled = false;
}

iniciar();
