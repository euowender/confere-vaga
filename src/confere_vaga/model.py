"""Multinomial Naive Bayes classifier (from scratch) + final risk score.

The final score combines two independent views of the ad:

    final = 0.5 * rule_score + 0.5 * (P(golpe) * 100)

where rule_score is the capped sum of explainable rule weights
(features.py) and P(golpe) is the Naive Bayes posterior over the ad's
tokens. The 50/50 blend is deliberate: rules give auditable reasons,
Naive Bayes catches wording patterns the rules do not list, and neither
view alone can push an ad into the critical band without support from
the other.

Risk bands: baixo < 35 <= moderado < 60 <= alto < 85 <= critico.
Classification threshold for metrics: final >= 50 -> "golpe".
"""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict

from .dataset import Ad
from .features import extract_signals, normalize, rule_score

CLASSES = ("golpe", "legitima")
THRESHOLDS = {"moderado": 35, "alto": 60, "critico": 85}
CLASSIFY_AT = 50
RULE_WEIGHT = 0.5
NB_WEIGHT = 0.5

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(normalize(text))


class NaiveBayes:
    """Multinomial Naive Bayes with Laplace (add-1) smoothing."""

    def __init__(self) -> None:
        self.log_prior: dict[str, float] = {}
        self.log_prob: dict[str, dict[str, float]] = {c: {} for c in CLASSES}
        self.vocab: set[str] = set()

    def fit(self, ads: list[Ad]) -> "NaiveBayes":
        counts: dict[str, Counter] = {c: Counter() for c in CLASSES}
        totals: dict[str, int] = defaultdict(int)
        docs: Counter = Counter()
        for ad in ads:
            docs[ad.label] += 1
            tokens = tokenize(ad.text)
            counts[ad.label].update(tokens)
            totals[ad.label] += len(tokens)
            self.vocab.update(tokens)
        total_docs = sum(docs.values())
        v = len(self.vocab)
        for c in CLASSES:
            self.log_prior[c] = math.log(docs[c] / total_docs)
            denom = totals[c] + v
            self.log_prob[c] = {
                tok: math.log((counts[c][tok] + 1) / denom) for tok in self.vocab
            }
            self._default = {c: math.log(1 / denom) for c in CLASSES}
        return self

    def log_scores(self, text: str) -> dict[str, float]:
        tokens = [t for t in tokenize(text) if t in self.vocab]
        scores = {}
        for c in CLASSES:
            s = self.log_prior[c]
            lp = self.log_prob[c]
            default = self._default[c]
            for tok in tokens:
                s += lp.get(tok, default)
            scores[c] = s
        return scores

    def predict_proba(self, text: str) -> dict[str, float]:
        scores = self.log_scores(text)
        m = max(scores.values())
        exps = {c: math.exp(s - m) for c, s in scores.items()}
        total = sum(exps.values())
        return {c: exps[c] / total for c in CLASSES}

    def informative_tokens(self, limit: int = 400) -> dict[str, dict[str, float]]:
        """Tokens with the largest |log-prob difference| between classes."""
        ranked = sorted(
            self.vocab,
            key=lambda t: abs(self.log_prob["golpe"][t] - self.log_prob["legitima"][t]),
            reverse=True,
        )[:limit]
        return {
            tok: {
                "golpe": round(self.log_prob["golpe"][tok], 4),
                "legitima": round(self.log_prob["legitima"][tok], 4),
            }
            for tok in ranked
        }


def risk_band(score: int) -> str:
    if score >= THRESHOLDS["critico"]:
        return "critico"
    if score >= THRESHOLDS["alto"]:
        return "alto"
    if score >= THRESHOLDS["moderado"]:
        return "moderado"
    return "baixo"


def analyze(text: str, nb: NaiveBayes) -> dict:
    """Full triage of one ad text: signals, NB probability, final score."""
    signals = extract_signals(text)
    r_score = rule_score(signals)
    proba = nb.predict_proba(text)
    final = int(round(RULE_WEIGHT * r_score + NB_WEIGHT * proba["golpe"] * 100))
    final = max(0, min(100, final))
    return {
        "score": final,
        "band": risk_band(final),
        "predicted": "golpe" if final >= CLASSIFY_AT else "legitima",
        "rule_score": r_score,
        "nb_prob_golpe": round(proba["golpe"], 4),
        "signals": [
            {"id": s.id, "label": s.label, "weight": s.weight, "evidence": s.evidence}
            for s in signals
        ],
    }
