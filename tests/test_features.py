import unittest

from confere_vaga.features import RULES, extract_signals, normalize, rule_score


def ids(text):
    return {s.id for s in extract_signals(text)}


class TestRules(unittest.TestCase):
    def test_pede_pagamento_pix_treinamento(self):
        self.assertIn("pede_pagamento", ids("Faça um Pix de R$ 89,90 referente ao treinamento inicial."))

    def test_pede_pagamento_taxa(self):
        self.assertIn("pede_pagamento", ids("É necessário pagar uma taxa de inscrição de R$ 49,90."))

    def test_pede_codigo(self):
        self.assertIn("pede_codigo", ids("Me passe o código de verificação que chegou no seu celular."))

    def test_pagamento_por_tarefas(self):
        self.assertIn("pagamento_por_tarefas", ids("Ganhe dinheiro curtindo vídeos e avaliando produtos."))

    def test_pede_dados_bancarios(self):
        self.assertIn("pede_dados_bancarios", ids("Informe seus dados bancários (agência e conta)."))

    def test_pede_documentos_antes(self):
        self.assertIn("pede_documentos_antes", ids("Envie foto do RG e uma selfie com o documento."))

    def test_salario_irreal_pattern(self):
        self.assertIn("salario_irreal", ids("Ganhe R$ 800,00 por dia de casa, sem experiência."))

    def test_salario_irreal_median(self):
        text = "Vaga de Auxiliar Administrativo. Salário de R$ 9.500,00 mensais. Entrevista presencial."
        self.assertIn("salario_irreal", ids(text))

    def test_salario_compativel_nao_dispara(self):
        text = "Vaga de Auxiliar Administrativo. Salário de R$ 2.400,00. Processo seletivo com entrevista."
        self.assertNotIn("salario_irreal", ids(text))

    def test_urgencia(self):
        self.assertIn("urgencia", ids("Comece hoje mesmo, últimas vagas disponíveis!"))

    def test_contato_whatsapp(self):
        self.assertIn("contato_whatsapp_pessoal", ids("Chama no zap: (11) 98765-4321."))

    def test_link_encurtado(self):
        self.assertIn("link_encurtado", ids("Cadastre-se pelo link: bit.ly/vaga-2026"))

    def test_empresa_generica(self):
        self.assertIn("empresa_generica", ids("Empresa confidencial de grande porte contrata."))

    def test_erros_portugues(self):
        self.assertIn("erros_portugues", ids("Otima oportunidade pra voce ganhar dinhero rapido"))

    def test_sem_processo_seletivo_explicito(self):
        self.assertIn("sem_processo_seletivo", ids("Contratação sem processo seletivo, sem entrevista."))

    def test_sem_processo_seletivo_por_ausencia(self):
        self.assertIn("sem_processo_seletivo", ids("Vaga remota, chama no WhatsApp e começa."))

    def test_legit_ad_fires_nothing_serious(self):
        text = (
            "A TechBrasil Sistemas LTDA (CNPJ 12.345.678/0001-90) contrata Analista de Suporte. "
            "Salário de R$ 3.900,00. Processo seletivo: análise de currículo e entrevista com o RH. "
            "Envie seu currículo para rh@techbrasil.com.br."
        )
        fired = ids(text)
        self.assertNotIn("pede_pagamento", fired)
        self.assertNotIn("pede_codigo", fired)
        self.assertNotIn("sem_processo_seletivo", fired)
        self.assertLessEqual(rule_score(extract_signals(text)), 10)

    def test_evidence_is_substring(self):
        text = "Para garantir sua vaga, faça um Pix de R$ 89,90 referente ao treinamento inicial."
        signals = extract_signals(text)
        pay = [s for s in signals if s.id == "pede_pagamento"][0]
        self.assertTrue(pay.evidence)
        self.assertIn(normalize(pay.evidence)[:10], normalize(text))

    def test_every_signal_has_label_and_weight(self):
        for rule in RULES:
            self.assertTrue(rule["label"])
            self.assertGreater(rule["weight"], 0)
            self.assertLessEqual(rule["weight"], 30)

    def test_rule_score_capped_at_100(self):
        text = (
            "Faça um Pix para o treinamento. Me passe o código de verificação. "
            "Ganhe curtindo vídeos. Informe dados bancários. Envie foto do RG. "
            "Comece hoje, últimas vagas! bit.ly/x Empresa confidencial."
        )
        self.assertEqual(rule_score(extract_signals(text)), 100)

    def test_accent_insensitive(self):
        self.assertIn("pede_codigo", ids("ME PASSE O CODIGO DE VERIFICACAO AGORA"))

    def test_normalize_strips_accents(self):
        self.assertEqual(normalize("Inscrição ÇÃ"), "inscricao ca")


if __name__ == "__main__":
    unittest.main()
