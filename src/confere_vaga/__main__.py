"""CLI: python -m confere_vaga build

Runs the full pipeline: synthetic dataset -> stratified split ->
Naive Bayes training -> test-set evaluation (docs/metrics.json) ->
browser model export (web/data/model.json).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .dataset import generate_dataset, split_dataset
from .evaluate import evaluate, save_metrics
from .export import export_model
from .model import NaiveBayes, analyze

ROOT = Path(__file__).resolve().parents[2]


def cmd_build(_args: argparse.Namespace) -> int:
    ads = generate_dataset()
    train, test = split_dataset(ads)
    nb = NaiveBayes().fit(train)
    metrics = evaluate(nb, test)
    metrics["train_size"] = len(train)
    metrics["dataset_size"] = len(ads)
    save_metrics(metrics, ROOT / "docs" / "metrics.json")
    export_model(nb, metrics, test, ROOT / "web" / "data" / "model.json")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    ads = generate_dataset()
    train, _test = split_dataset(ads)
    nb = NaiveBayes().fit(train)
    text = Path(args.file).read_text(encoding="utf-8") if args.file else args.text
    print(json.dumps(analyze(text, nb), ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="confere_vaga")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build", help="train, evaluate and export the model")
    check = sub.add_parser("check", help="analyse one ad text")
    check.add_argument("--text", default="")
    check.add_argument("--file", default="")
    args = parser.parse_args()
    if args.command == "build":
        return cmd_build(args)
    return cmd_check(args)


if __name__ == "__main__":
    raise SystemExit(main())
