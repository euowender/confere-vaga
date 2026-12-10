"""Explainable signal extraction (rules) for job-ad triage.

Each rule has a stable id, a Portuguese label shown to the user, a weight
(how strongly the signal suggests a scam, on a 0-100 risk scale) and a list
of regex patterns. Patterns are deliberately simple so the same rules can
run in the browser (JavaScript RegExp with the "i" flag) from model.json.

A fired rule returns the evidence substring matched in the ad text, so the
user always sees *why* a signal was flagged.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass
class Signal:
    id: str
    label: str
    weight: int
    evidence: str


# Median monthly salary (BRL) per role, used by the salario_irreal rule.
SALARY_MEDIANS = {
    "auxiliar administrativo": 2300,
    "atendente": 2400,
    "vendedor": 2800,
    "operador de caixa": 2200,
    "programador": 4500,
    "analista de suporte": 3800,
    "motorista": 3400,
    "recepcionista": 2300,
    "estoquista": 2250,
    "marketing": 3200,
    "auxiliar": 2200,
}

RULES: list[dict] = [
    {
        "id": "pede_pagamento",
        "label": "Pede pagamento ao candidato",
        "weight": 30,
        "patterns": [
            r"(pague|pagamento|deposite|deposito|pix|taxa|transferencia).{0,50}(treinamento|exame|uniforme|kit|material|inscricao|matricula|curso)",
            r"taxa de (inscricao|treinamento|matricula)",
            r"pagamento antecipado",
            r"pix de r\$",
        ],
    },
    {
        "id": "pede_codigo",
        "label": "Pede código de verificação ou senha",
        "weight": 30,
        "patterns": [
            r"codigo de verificacao",
            r"(passe|envie|informe|me passe).{0,30}codigo.{0,30}(sms|celular|verificacao)",
            r"(informe|envie|passe).{0,20}senha",
        ],
    },
    {
        "id": "pagamento_por_tarefas",
        "label": "Promete pagamento por tarefas simples",
        "weight": 25,
        "patterns": [
            r"curtindo videos|curta videos|curtir videos",
            r"avaliando produtos|avaliar produtos",
            r"(pagamento|receba|ganhe).{0,30}por (tarefa|cada tarefa)",
            r"seguindo perfis|seguir perfis",
        ],
    },
    {
        "id": "pede_dados_bancarios",
        "label": "Pede dados bancários ou do cartão",
        "weight": 20,
        "patterns": [
            r"dados bancarios",
            r"agencia e conta",
            r"numero do cartao",
            r"conta corrente para (depositar|cadastro)",
        ],
    },
    {
        "id": "pede_documentos_antes",
        "label": "Pede foto de documento ou selfie antes da entrevista",
        "weight": 18,
        "patterns": [
            r"(envie|mande|foto|copia).{0,40}(rg|cpf|documento|selfie)",
            r"selfie (com|segurando) (o )?documento",
        ],
    },
    {
        "id": "salario_irreal",
        "label": "Salário irreal para a função",
        "weight": 20,
        "patterns": [
            r"r\$\s*[3-9]\d{2,}(?:,\d{2})?\s*(por|/)\s*(dia|semana)",
            r"sem experiencia.{0,60}r\$\s*[5-9]\d{3}",
            r"r\$\s*1[0-9]\.\d{3}.{0,40}(iniciante|sem experiencia|2 horas)",
        ],
    },
    {
        "id": "contato_whatsapp_pessoal",
        "label": "Contato apenas por WhatsApp pessoal",
        "weight": 12,
        "patterns": [
            r"chama no zap",
            r"me chama no whatsapp",
            r"whatsapp pessoal",
            r"chamar no whatsapp \(?\d{2}\)?\s*9\d{4}",
        ],
    },
    {
        "id": "urgencia",
        "label": "Urgência artificial para decidir",
        "weight": 10,
        "patterns": [
            r"comece hoje",
            r"ultimas vagas",
            r"vagas limitadas",
            r"so hoje",
            r"contratacao imediata",
            r"inicio imediato.{0,30}(urgente|hoje|ja)",
        ],
    },
    {
        "id": "link_encurtado",
        "label": "Usa link encurtado que esconde o destino",
        "weight": 10,
        "patterns": [
            r"bit\.ly/",
            r"tinyurl\.com/",
            r"abre\.ai/",
            r"is\.gd/",
            r"link encurtado",
        ],
    },
    {
        "id": "empresa_generica",
        "label": "Empresa não identificada (genérica ou confidencial)",
        "weight": 10,
        "patterns": [
            r"empresa confidencial",
            r"grande empresa do ramo",
            r"empresa do ramo",
            r"empresa de grande porte (esta|busca|contrata)",
        ],
    },
    {
        "id": "erros_portugues",
        "label": "Erros graves de português no anúncio",
        "weight": 8,
        "patterns": [
            r"\b(otima|escelente|dinhero|aproveita|voce|nao perca|ganhando bem)\b",
        ],
    },
    {
        "id": "sem_processo_seletivo",
        "label": "Sem processo seletivo (contratação direta sem entrevista)",
        "weight": 8,
        "patterns": [
            r"sem entrevista",
            r"sem processo seletivo",
            r"nao precisa de curriculo",
            r"contratacao direta pelo whatsapp",
        ],
        "absence_of": ["entrevista", "processo seletivo", "curriculo", "triagem", "etapas"],
    },
]

RULES_BY_ID = {r["id"]: r for r in RULES}


def normalize(text: str) -> str:
    """Lowercase + strip accents, for accent-insensitive matching."""
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def _find_evidence(pattern: str, normalized: str, original: str) -> str | None:
    m = re.search(pattern, normalized)
    if not m:
        return None
    start, end = m.span()
    snippet = original[start:end].strip()
    return snippet[:120] if snippet else normalized[start:end][:120]


def _parse_salary(text: str) -> float | None:
    m = re.search(r"r\$\s*([\d.]+)(?:,(\d{2}))?", text)
    if not m:
        return None
    value = float(m.group(1).replace(".", ""))
    if m.group(2):
        value += int(m.group(2)) / 100
    return value


def _salary_is_unreal(normalized: str, original: str) -> str | None:
    """Median-based check: salary far above the role's market median."""
    salary = _parse_salary(normalized)
    if salary is None:
        return None
    # Daily/weekly amounts are handled by patterns; here: monthly scale.
    if salary < 3000:
        return None
    for role, median in SALARY_MEDIANS.items():
        if role in normalized and salary > median * 2.2:
            m = re.search(r"r\$\s*[\d.,]+", normalized)
            return original[m.start():m.end()] if m else f"R$ {salary:.0f}"
    if salary >= 9500 and ("sem experiencia" in normalized or "iniciante" in normalized):
        m = re.search(r"r\$\s*[\d.,]+", normalized)
        return original[m.start():m.end()] if m else f"R$ {salary:.0f}"
    return None


def extract_signals(text: str) -> list[Signal]:
    """Run every rule over the ad text; return fired signals with evidence."""
    normalized = normalize(text)
    fired: list[Signal] = []
    for rule in RULES:
        evidence: str | None = None
        for pattern in rule["patterns"]:
            evidence = _find_evidence(pattern, normalized, text)
            if evidence:
                break
        if evidence is None and rule["id"] == "salario_irreal":
            evidence = _salary_is_unreal(normalized, text)
        if evidence is None and "absence_of" in rule:
            if not any(term in normalized for term in rule["absence_of"]):
                evidence = "(nenhuma menção a entrevista, currículo ou processo seletivo)"
        if evidence:
            fired.append(
                Signal(
                    id=rule["id"],
                    label=rule["label"],
                    weight=rule["weight"],
                    evidence=evidence,
                )
            )
    return fired


def rule_score(signals: list[Signal]) -> int:
    """Sum of fired weights, capped at 100."""
    return min(100, sum(s.weight for s in signals))
