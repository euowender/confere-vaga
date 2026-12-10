"""Export the browser-ready model (web/data/model.json).

The frontend re-runs the same inference in JavaScript: it applies the
rules (regex patterns + weights), scores the text with the exported
Naive Bayes token log-probabilities and priors, blends both views with
the same 50/50 weights and maps the result to the same risk bands.
"""

from __future__ import annotations

import json
from pathlib import Path

from .dataset import Ad
from .features import RULES, SALARY_MEDIANS
from .model import CLASSIFY_AT, NB_WEIGHT, RULE_WEIGHT, THRESHOLDS, NaiveBayes, analyze


def _pick_examples(nb: NaiveBayes, test_ads: list[Ad]) -> list[dict]:
    examples: list[dict] = []
    for label, want in (("golpe", 3), ("legitima", 3)):
        picked = 0
        for ad in test_ads:
            if ad.label != label or picked >= want:
                continue
            result = analyze(ad.text, nb)
            if result["predicted"] != label:
                continue
            examples.append(
                {
                    "title": ad.title,
                    "text": ad.text,
                    "expected": label,
                    "score": result["score"],
                    "band": result["band"],
                }
            )
            picked += 1
    return examples


def build_model_dict(nb: NaiveBayes, metrics: dict, test_ads: list[Ad]) -> dict:
    rules = []
    for rule in RULES:
        entry = {
            "id": rule["id"],
            "label": rule["label"],
            "weight": rule["weight"],
            "patterns": rule["patterns"],
        }
        if "absence_of" in rule:
            entry["absence_of"] = rule["absence_of"]
        rules.append(entry)
    return {
        "rules": rules,
        "salary_medians": SALARY_MEDIANS,
        "nb": {
            "prior": {c: round(nb.log_prior[c], 4) for c in ("golpe", "legitima")},
            "tokens": nb.informative_tokens(limit=400),
        },
        "blend": {"rule_weight": RULE_WEIGHT, "nb_weight": NB_WEIGHT},
        "classify_at": CLASSIFY_AT,
        "thresholds": THRESHOLDS,
        "metrics": metrics,
        "examples": _pick_examples(nb, test_ads),
    }


def export_model(nb: NaiveBayes, metrics: dict, test_ads: list[Ad], path: Path) -> dict:
    model = build_model_dict(nb, metrics, test_ads)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(model, ensure_ascii=False, indent=2), encoding="utf-8")
    return model
