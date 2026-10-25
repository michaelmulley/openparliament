from django.test import SimpleTestCase

from parliament.text_analysis.frequencymodel import ngram_iterator, text_token_iterator


class FrenchTokenizingTest(SimpleTestCase):

    text = "Le chef de l’opposition veut 30 000 $ pour l'économie des États‑Unis."

    def test_words(self):
        self.assertEqual(list(text_token_iterator(self.text, 'fr', strip_elisions=True)),
                         ['le', 'chef', 'de', 'opposition', 'veut', '30000', 'pour', 'économie',
                          'des', 'états-unis'])

    def test_phrases_keep_elisions(self):
        trigrams = list(ngram_iterator(text_token_iterator(self.text, 'fr'), 3))
        self.assertIn("chef de l’opposition", trigrams)
        self.assertIn("pour l'économie des", trigrams)
