import unittest

from confere_vaga.dataset import generate_dataset, split_dataset


class TestDataset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ads = generate_dataset()

    def test_size(self):
        self.assertEqual(len(self.ads), 240)

    def test_balanced_classes(self):
        golpes = [a for a in self.ads if a.label == "golpe"]
        legit = [a for a in self.ads if a.label == "legitima"]
        self.assertEqual(len(golpes), 120)
        self.assertEqual(len(legit), 120)

    def test_deterministic(self):
        again = generate_dataset()
        self.assertEqual([a.text for a in self.ads], [a.text for a in again])

    def test_scams_have_signals(self):
        for ad in self.ads:
            if ad.label == "golpe":
                self.assertGreaterEqual(len(ad.signals), 2)

    def test_legit_have_no_signals(self):
        for ad in self.ads:
            if ad.label == "legitima":
                self.assertEqual(ad.signals, [])

    def test_legit_mentions_cnpj_and_process(self):
        for ad in self.ads:
            if ad.label == "legitima":
                self.assertIn("CNPJ", ad.description)
                self.assertIn("processo seletivo", ad.description.lower())

    def test_split_sizes(self):
        train, test = split_dataset(self.ads)
        self.assertEqual(len(train), 168)
        self.assertEqual(len(test), 72)

    def test_split_is_stratified(self):
        train, test = split_dataset(self.ads)
        self.assertEqual(sum(1 for a in test if a.label == "golpe"), 36)
        self.assertEqual(sum(1 for a in test if a.label == "legitima"), 36)
        self.assertEqual(sum(1 for a in train if a.label == "golpe"), 84)

    def test_split_no_overlap(self):
        train, test = split_dataset(self.ads)
        self.assertFalse({id(a) for a in train} & {id(a) for a in test})

    def test_text_contains_all_fields(self):
        ad = self.ads[0]
        for part in (ad.title, ad.company, ad.description, ad.salary, ad.contact):
            self.assertIn(part, ad.text)


if __name__ == "__main__":
    unittest.main()
