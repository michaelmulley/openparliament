import datetime
import json
from unittest import mock

from django.test import SimpleTestCase, TestCase

from parliament.summaries.checks import MARKDOWN_LINK_URL, LinkError, munge_urls, unmunge_urls
from parliament.summaries.generation import translate
from parliament.summaries.models import Summary
from parliament.summaries.prompts import parse_translation, translation_input


class TranslationParsingTest(SimpleTestCase):

    strings = ['Members [debate housing](/debates/2026/6/18/a-1/) and [taxes](/debates/2026/6/18/b-2/).',
               'Petitions']

    def resp(self, translations):
        return json.dumps({'translations': translations})

    def test_accepts_moved_links(self):
        translations = ['Les députés débattent des [impôts](/debates/2026/6/18/b-2/) et du [logement](/debates/2026/6/18/a-1/).',
                        'Pétitions']
        self.assertEqual(parse_translation(self.resp(translations), translation_input(self.strings)), translations)

    def test_rejects_changed_links(self):
        with self.assertRaises(LinkError):
            parse_translation(self.resp(['Les députés débattent du [logement](/debates/2026/6/18/a-1/).', 'Pétitions']),
                              translation_input(self.strings))

    def test_rejects_wrong_count_or_blank(self):
        with self.assertRaises(ValueError):
            parse_translation(self.resp(['Pétitions']), translation_input(self.strings))
        with self.assertRaises(ValueError):
            parse_translation(self.resp([self.strings[0], ' ']), translation_input(self.strings))

    def test_markdown_link_urls_mask_without_punctuation(self):
        text = 'See [this](/debates/2026/6/18/a-1/), and [that](/committees/finance/45-1/3/b-2/#p4).'
        munged, lookup = munge_urls(text, pattern=MARKDOWN_LINK_URL)
        self.assertNotIn('/debates/', munged)
        self.assertIn('), and [that](/st/', munged)
        self.assertTrue(munged.endswith(').'))
        self.assertEqual(unmunge_urls(munged, lookup), text)


class TranslateSummaryTest(TestCase):

    def test_hansard_topics_reassembly(self):
        sections = [
            {'slug': 'a-1', 'display_heading': 'Petitions', 'wordcount': 900,
             'subheds': [['Rural cell service', 'a-1'], ['Rural cell service', 'b-2']]},
            {'slug': 'c-1', 'display_heading': 'Housing', 'wordcount': 5000, 'subheds': [],
             'summary_text': 'Members debate [housing](/debates/2026/6/18/c-1/).',
             'summary_chunks': ['The Bloc asks about rents.']},
        ]
        summary = Summary.objects.create(summary_type='hansard_topics', identifier='/debates/2026/6/18/',
                                         summary_json_en=sections, summarized_statement_count=3,
                                         latest_statement_date=datetime.date(2026, 6, 18), metadata=[{'model': 'x'}])

        sent = []
        def fake_llm(prompt, text, model=None):
            strings = json.loads(text)['strings']
            sent.extend(strings)
            return json.dumps({'translations': ['FR ' + s for s in strings]}), {'model': 'quick'}

        with mock.patch.object(translate, '_glossary', return_value={'Petitions': 'Pétitions'}), \
                mock.patch.object(translate, 'call_llm', side_effect=fake_llm):
            translate.translate_summary(summary)

        summary.refresh_from_db()
        fr = summary.summary_json_fr
        # Official names are substituted directly, and repeated strings sent once
        self.assertEqual(fr[0]['display_heading'], 'Pétitions')
        self.assertEqual(sent.count('Rural cell service'), 1)
        self.assertEqual(fr[0]['subheds'], [['FR Rural cell service', 'a-1'], ['FR Rural cell service', 'b-2']])
        self.assertEqual(fr[1]['summary_text'], 'FR Members debate [housing](/debates/2026/6/18/c-1/).')
        self.assertEqual(fr[1]['summary_chunks'], ['FR The Bloc asks about rents.'])
        self.assertEqual(fr[1]['wordcount'], 5000)
        self.assertEqual(summary.summary_json_en, sections)
        self.assertEqual(summary.metadata, [{'model': 'x'}, {'model': 'quick', 'tag': 'translate - fr'}])

    def test_retranslates_only_strings_with_broken_links(self):
        strings = ['Members [debate](/debates/2026/6/18/c-1/).', 'The [Bloc](/debates/2026/6/18/d-1/) objects.']
        calls = []
        def fake_llm(prompt, text, model=None):
            sent = json.loads(text)['strings']
            calls.append(sent)
            out = ['FR ' + s for s in sent]
            if len(calls) == 1:
                out[1] = 'FR The [Bloc](/debates/2026/6/18/d-1/ objects.'  # mangled link
            return json.dumps({'translations': out}), {'model': 'quick'}
        with mock.patch.object(translate, 'call_llm', side_effect=fake_llm):
            translations, metadata = translate._translate_strings(strings, {})
        self.assertEqual(calls, [strings, strings[1:]])
        self.assertEqual(translations, ['FR ' + s for s in strings])
        self.assertEqual(len(metadata), 2)
