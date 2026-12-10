# confere-vaga

A triage tool that helps job seekers spot fake job ads and employment scams. Paste the text of a job posting and it returns a risk score from 0 to 100, the risk band (low, moderate, high, critical), and — most importantly — the specific warning signals it found, each with the exact excerpt from the ad that triggered it.

**Live demo:** https://euowender.github.io/confere-vaga/

## Why this exists

Job scams follow repeatable patterns: asking the candidate to pay for "training" or an admission exam, requesting a verification code, promising unrealistic pay for simple tasks, pressuring with artificial urgency, or asking for document photos before any interview. A candidate in a hurry can miss these signals. confere-vaga reads the ad first and points at each one, in plain language, so the person can decide with evidence instead of gut feeling.

This is a triage aid, not a guarantee: a low score means no known signal was found, not that an ad is certainly legitimate. Always confirm the opening through the company's official channels before sharing documents or money.

## How it works

The score blends two independent views of the ad, 50/50:

1. **Explainable rules** (`src/confere_vaga/features.py`) — 12 documented signals with weights: payment requests, verification-code requests, pay-per-task promises, bank-data requests, document photos before an interview, unrealistic salary (checked against a per-role market median), personal-WhatsApp-only contact, artificial urgency, shortened links, unidentified company, severe Portuguese errors, and absence of any selection process. Every fired rule returns the evidence substring from the ad.
2. **Naive Bayes classifier** (`src/confere_vaga/model.py`) — a multinomial Naive Bayes implemented from scratch (Laplace smoothing) over the ad's tokens, trained on the training split. It catches wording patterns the rules do not list.

`final = 0.5 * rule_score + 0.5 * (P(scam) * 100)`, mapped to bands: low < 35, moderate < 60, high < 85, critical >= 85. Neither view alone can push an ad into the critical band without support from the other.

The browser demo runs the same inference client-side from `web/data/model.json` (rules, token log-probabilities, priors, thresholds and examples exported by the Python engine). No ad text leaves the user's device.

## Data and evaluation

The dataset is **synthetic and labelled**: 240 Portuguese job ads generated from templates (120 legitimate, 120 scams) with randomised company, role, city and salary slots. Scam ads combine subsets of the documented real-world signals; legitimate ads name a company with a CNPJ, describe a selection process and offer a compatible salary. The split is stratified 70/30 (168 train / 72 test) with a fixed seed.

Measured on the held-out test split (`docs/metrics.json`):

| Metric | Value |
| --- | --- |
| Precision | 1.00 |
| Recall | 1.00 |
| F1 | 1.00 |
| Accuracy | 1.00 |
| Confusion matrix | TP 36, FP 0, TN 36, FN 0 |

These numbers describe this synthetic benchmark, whose classes are well separated by construction — they are not a claim about real-world job boards. The value of the evaluation is regression protection: the test suite fails if the F1 on this benchmark drops below 0.85.

## Quick start

Requires Python 3.11+. No third-party packages.

```bash
PYTHONPATH=src python -m confere_vaga build
```

This regenerates the dataset, trains the classifier, evaluates it on the test split (`docs/metrics.json`) and exports the browser model (`web/data/model.json`).

Analyse a single ad from the CLI:

```bash
PYTHONPATH=src python -m confere_vaga check --text "Vaga remota. Faça um Pix para o treinamento..."
```

Run the tests (54 tests):

```bash
PYTHONPATH=src python -m unittest discover -s tests
```

## Structure

```
src/confere_vaga/
  dataset.py    synthetic labelled ads + stratified split
  features.py   12 explainable rules with evidence extraction
  model.py      Naive Bayes from scratch + blended risk score
  evaluate.py   precision/recall/F1 + confusion matrix
  export.py     browser-ready model.json export
  __main__.py   CLI (build / check)
tests/          54 unittest tests
web/            static demo (vanilla JS, client-side inference)
docs/           metrics.json
```

## Limitations

- Synthetic training data: real scams evolve, and wording outside the templates may score lower than it should.
- The salary check uses a small per-role median table for common Brazilian roles; unusual roles fall back to pattern-based checks.
- A low score is not proof of legitimacy. When in doubt, verify the opening on the company's official website and never pay to be hired.
