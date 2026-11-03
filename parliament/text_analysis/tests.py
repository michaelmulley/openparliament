import json
from unittest import mock

from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings

from parliament.text_analysis.frequencymodel import ngram_iterator, text_token_iterator
from parliament.text_analysis.models import TextAnalysis
from parliament.text_analysis.views import TextAnalysisView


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


class TopWordTest(SimpleTestCase):

    def test_only_phrases(self):
        analysis = TextAnalysis(probability_data_json=json.dumps([{'text': 'séance est levée', 'score': 3}]))
        self.assertIsNone(analysis.top_word)


@override_settings(PARLIAMENT_GENERATE_TEXT_ANALYSIS=True, LANGUAGE_CODE='en')
class OtherLanguageFailureTest(TestCase):

    def test_does_not_break_this_language(self):
        def get_analysis(request, lang, **kwargs):
            if lang == 'fr':
                raise ValueError("broken")
            return TextAnalysis(probability_data_json='[{"text": "housing", "score": 1}]')
        view = TextAnalysisView.as_view()
        with mock.patch.object(TextAnalysisView, 'get_analysis', side_effect=get_analysis), \
                self.assertLogs('parliament.text_analysis.views', 'ERROR'):
            response = view(RequestFactory().get('/debates/2026/9/25/text-analysis/'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(response.content), [{'text': 'housing', 'score': 1}])

    def test_missing_corpus_is_skipped_quietly(self):
        def get_analysis(request, lang, **kwargs):
            if lang == 'fr':
                raise FileNotFoundError("/language_models/electoral-reform.fr.3gram")
            return TextAnalysis(probability_data_json='[]')
        with mock.patch.object(TextAnalysisView, 'get_analysis', side_effect=get_analysis), \
                self.assertNoLogs('parliament.text_analysis.views'):
            response = TextAnalysisView.as_view()(RequestFactory().get('/committees/electoral-reform/42-1/46/text-analysis/'))
        self.assertEqual(response.status_code, 200)
