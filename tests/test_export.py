import json
import re
import unittest
from pathlib import Path

from confere_vaga.dataset import generate_dataset, split_dataset
from confere_vaga.evaluate import evaluate
from confere_vaga.export import build_model_dict, export_model
from confere_vaga.model import NaiveBayes

ROOT = Path(__file__).resolve().parents[1]


class TestExport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ads = generate_dataset()
        train, cls.test = split_dataset(ads)
        cls.nb = NaiveBayes().fit(train)
        cls.metrics = evaluate(cls.nb, cls.test)
        cls.model = build_model_dict(cls.nb, cls.metrics, cls.test)

    def test_top_level_keys(self):
        for key in ("rules", "nb", "thresholds", "metrics", "examples"):
            self.assertIn(key, self.model)

    def test_rules_contract(self):
        self.assertGreaterEqual(len(self.model["rules"]), 10)
        for rule in self.model["rules"]:
            self.assertIsInstance(rule["id"], str)
            self.assertIsInstance(rule["label"], str)
            self.assertIsInstance(rule["weight"], int)
            self.assertIsInstance(rule["patterns"], list)
            for pattern in rule["patterns"]:
                re.compile(pattern)  # must be a valid regex

    def test_nb_contract(self):
        nb = self.model["nb"]
        self.assertIn("golpe", nb["prior"])
        self.assertIn("legitima", nb["prior"])
        self.assertLessEqual(len(nb["tokens"]), 400)
        self.assertGreater(len(nb["tokens"]), 50)
        for entry in list(nb["tokens"].values())[:5]:
            self.assertIsInstance(entry["golpe"], float)
            self.assertIsInstance(entry["legitima"], float)

    def test_thresholds_contract(self):
        th = self.model["thresholds"]
        self.assertEqual(th, {"moderado": 35, "alto": 60, "critico": 85})

    def test_metrics_contract(self):
        m = self.model["metrics"]
        for key in ("precision", "recall", "f1", "confusion_matrix"):
            self.assertIn(key, m)

    def test_examples_contract(self):
        examples = self.model["examples"]
        self.assertEqual(len(examples), 6)
        self.assertEqual(sum(1 for e in examples if e["expected"] == "golpe"), 3)
        self.assertEqual(sum(1 for e in examples if e["expected"] == "legitima"), 3)
        for e in examples:
            self.assertTrue(e["title"])
            self.assertTrue(e["text"])
            self.assertGreaterEqual(e["score"], 0)
            self.assertLessEqual(e["score"], 100)

    def test_examples_scores_match_expected_side(self):
        for e in self.model["examples"]:
            if e["expected"] == "golpe":
                self.assertGreaterEqual(e["score"], 50)
            else:
                self.assertLess(e["score"], 50)

    def test_export_writes_valid_json(self):
        path = ROOT / "web" / "data" / "model.json"
        export_model(self.nb, self.metrics, self.test, path)
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertIn("rules", data)
        self.assertIn("nb", data)

    def test_model_json_size_reasonable(self):
        path = ROOT / "web" / "data" / "model.json"
        export_model(self.nb, self.metrics, self.test, path)
        self.assertLess(path.stat().st_size, 500_000)


if __name__ == "__main__":
    unittest.main()
