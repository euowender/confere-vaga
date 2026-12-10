"""Evaluation on the held-out test split; writes docs/metrics.json."""

from __future__ import annotations

import json
from pathlib import Path

from .dataset import Ad
from .model import NaiveBayes, analyze


def evaluate(nb: NaiveBayes, test_ads: list[Ad]) -> dict:
    tp = fp = tn = fn = 0
    for ad in test_ads:
        predicted = analyze(ad.text, nb)["predicted"]
        if ad.label == "golpe" and predicted == "golpe":
            tp += 1
        elif ad.label == "golpe":
            fn += 1
        elif predicted == "golpe":
            fp += 1
        else:
            tn += 1
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if (precision + recall)
        else 0.0
    )
    accuracy = (tp + tn) / len(test_ads) if test_ads else 0.0
    return {
        "test_size": len(test_ads),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "accuracy": round(accuracy, 4),
        "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "note": "Synthetic labelled dataset (see dataset.py); metrics describe this benchmark, not real-world job boards.",
    }


def save_metrics(metrics: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
