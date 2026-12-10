import unittest

from confere_vaga.dataset import generate_dataset, split_dataset
from confere_vaga.evaluate import evaluate
from confere_vaga.model import NaiveBayes, analyze, risk_band, tokenize

SCAM_TEXT = (
    "Vaga de Atendente remoto. Faça um Pix de R$ 89,90 para o treinamento e "
    "me passe o código de verificação. Comece hoje, últimas vagas! Chama no zap."
)
LEGIT_TEXT = (
    "A LogiNorte Transportes SA (CNPJ 98.765.432/0001-10) contrata Motorista Entregador. "
    "Salário de R$ 3.500,00. Processo seletivo: triagem de currículos, entrevista com o RH "
    "e teste prático. Envie seu currículo para rh@loginorte.com.br."
)


class TestModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ads = generate_dataset()
        cls.train, cls.test = split_dataset(ads)
        cls.nb = NaiveBayes().fit(cls.train)

    def test_tokenize(self):
        self.assertEqual(tokenize("Vaga de Emprego!"), ["vaga", "de", "emprego"])

    def test_nb_probabilities_sum_to_one(self):
        proba = self.nb.predict_proba(SCAM_TEXT)
        self.assertAlmostEqual(proba["golpe"] + proba["legitima"], 1.0, places=6)

    def test_nb_flags_obvious_scam(self):
        self.assertGreater(self.nb.predict_proba(SCAM_TEXT)["golpe"], 0.9)

    def test_nb_flags_obvious_legit(self):
        self.assertGreater(self.nb.predict_proba(LEGIT_TEXT)["legitima"], 0.9)

    def test_analyze_scam_high_score(self):
        result = analyze(SCAM_TEXT, self.nb)
        self.assertEqual(result["predicted"], "golpe")
        self.assertGreaterEqual(result["score"], 60)
        self.assertIn(result["band"], ("alto", "critico"))

    def test_analyze_legit_low_score(self):
        result = analyze(LEGIT_TEXT, self.nb)
        self.assertEqual(result["predicted"], "legitima")
        self.assertLess(result["score"], 35)
        self.assertEqual(result["band"], "baixo")

    def test_score_always_in_range(self):
        for ad in self.test:
            result = analyze(ad.text, self.nb)
            self.assertGreaterEqual(result["score"], 0)
            self.assertLessEqual(result["score"], 100)

    def test_risk_bands(self):
        self.assertEqual(risk_band(0), "baixo")
        self.assertEqual(risk_band(34), "baixo")
        self.assertEqual(risk_band(35), "moderado")
        self.assertEqual(risk_band(59), "moderado")
        self.assertEqual(risk_band(60), "alto")
        self.assertEqual(risk_band(84), "alto")
        self.assertEqual(risk_band(85), "critico")
        self.assertEqual(risk_band(100), "critico")

    def test_signals_explained_in_result(self):
        result = analyze(SCAM_TEXT, self.nb)
        fired = {s["id"] for s in result["signals"]}
        self.assertIn("pede_pagamento", fired)
        self.assertIn("pede_codigo", fired)
        for s in result["signals"]:
            self.assertTrue(s["label"])
            self.assertTrue(s["evidence"])

    def test_test_set_f1_at_least_085(self):
        metrics = evaluate(self.nb, self.test)
        self.assertGreaterEqual(metrics["f1"], 0.85)

    def test_confusion_matrix_sums_to_test_size(self):
        metrics = evaluate(self.nb, self.test)
        cm = metrics["confusion_matrix"]
        self.assertEqual(cm["tp"] + cm["fp"] + cm["tn"] + cm["fn"], len(self.test))

    def test_informative_tokens_limited(self):
        tokens = self.nb.informative_tokens(limit=50)
        self.assertLessEqual(len(tokens), 50)
        for entry in tokens.values():
            self.assertIn("golpe", entry)
            self.assertIn("legitima", entry)

    def test_empty_text_does_not_crash(self):
        result = analyze("", self.nb)
        self.assertGreaterEqual(result["score"], 0)
        self.assertLessEqual(result["score"], 100)


if __name__ == "__main__":
    unittest.main()
