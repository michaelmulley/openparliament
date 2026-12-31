import datetime
from unittest import mock

import requests
from django.core.cache import cache
from django.db import connection
from django.template.loader import render_to_string
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from parliament import jobs
from parliament.committees.models import CommitteeMeeting
from parliament.core.models import Session
from parliament.hansards.models import Document, Statement
from parliament.imports import captions as captions_module, parlvu


def _event(title, key):
    return {'Title': title, 'ForeignKey': key}


class FindSittingTest(TestCase):

    def test_skips_question_period_and_committees(self):
        events = [
            _event('Question Period for HoC Sitting No. 175', '13744000'),
            _event('JUST Meeting No. 175', '1'),
            _event('HoC Sitting No. 175', '13721468'),
        ]
        self.assertEqual(parlvu.find_sitting_video_id(events, '175'), 13721468)

    def test_lettered_sitting(self):
        events = [_event('HoC Sitting No. 37', '1'), _event('HoC Sitting No. A-37', '2')]
        self.assertEqual(parlvu.find_sitting_video_id(events, '37A'), 2)
        self.assertEqual(parlvu.find_sitting_video_id(events, '37-A'), 2)
        self.assertEqual(parlvu.find_sitting_video_id(events, '37'), 1)

    def test_number_mismatch(self):
        events = [_event('HoC Sitting No. 27', '1')]
        self.assertEqual(parlvu.find_sitting_video_id(events, '25'), 1)
        # Ambiguous, so don't guess
        events.append(_event('HoC Sitting No. 28', '2'))
        self.assertIsNone(parlvu.find_sitting_video_id(events, '25'))

    def test_no_usable_video(self):
        self.assertIsNone(parlvu.find_sitting_video_id([], '1'))
        self.assertIsNone(parlvu.find_sitting_video_id([_event('HoC Sitting No. 1', None)], '1'))


class ImportVideosTest(TestCase):

    def setUp(self):
        self.session = Session.objects.create(
            id='99-1', name='Test', start=datetime.date(2000, 1, 1), parliamentnum=99, sessnum=1)

    def _debate(self, source_id, date, **kwargs):
        return Document.objects.create(document_type=Document.DEBATE, session=self.session,
            source_id=source_id, number=str(source_id), date=date, **kwargs)

    def test_import(self):
        new = self._debate(1, datetime.date(2026, 11, 30))
        failing = self._debate(2, datetime.date(2026, 11, 27))
        done = self._debate(3, datetime.date(2026, 11, 26), video_id=5)
        old = self._debate(4, datetime.date(1999, 11, 26))

        def fetch(date):
            if date == failing.date:
                raise requests.ConnectionError
            return [_event('HoC Sitting No. 1', '77')]
        with mock.patch.object(parlvu, 'fetch_events', side_effect=fetch) as m:
            self.assertEqual(parlvu.import_debate_videos(delay=0), 1)
        self.assertEqual(m.call_count, 2)
        for doc, expected in ((new, 77), (failing, None), (done, 5), (old, None)):
            doc.refresh_from_db()
            self.assertEqual(doc.video_id, expected)

    def test_unexpected_responses(self):
        for day in (26, 27, 30):
            self._debate(day, datetime.date(2026, 11, day))
        responses = [{'ContentEntityDatas': None}, ['?'],
            {'ContentEntityDatas': [_event('HoC Sitting No. 26', '77')]}]
        with mock.patch.object(parlvu.requests, 'get') as m:
            m.return_value.json.side_effect = responses
            self.assertEqual(parlvu.import_debate_videos(delay=0), 1)
        self.assertEqual(Document.objects.get(source_id=26).video_id, 77)

    def test_runs_after_debates_are_imported(self):
        with (mock.patch.object(jobs, 'hansards_load'), mock.patch.object(jobs, 'hansards_parse'),
              mock.patch.object(parlvu, 'import_debate_videos', side_effect=RuntimeError) as m):
            with self.assertLogs(jobs.logger, 'ERROR'):
                jobs.hansards()
        self.assertEqual(m.call_count, 1)

    def test_job_is_limited_to_recent_debates(self):
        with mock.patch.object(parlvu, 'import_debate_videos') as m:
            jobs.debate_videos()
        self.assertEqual(m.call_args.kwargs['since'],
            datetime.date.today() - datetime.timedelta(days=60))


class EmbedURLTest(TestCase):

    def test_debate(self):
        self.assertIsNone(Document(document_type=Document.DEBATE).video_embed_url)
        self.assertEqual(Document(document_type=Document.DEBATE, video_id=7).video_embed_url,
            'https://www.ourcommons.ca/embed/en/m/7?ml=en&vt=watch')

    def test_meeting(self):
        past = dict(date=datetime.date(2020, 1, 1), start_time=datetime.time(9), source_id=7)
        self.assertIn('/m/7?', CommitteeMeeting(webcast=True, **past).video_embed_url)
        self.assertIsNone(CommitteeMeeting(webcast=False, **past).video_embed_url)
        past['source_id'] = None
        self.assertIsNone(CommitteeMeeting(webcast=True, **past).video_embed_url)
        self.assertIsNone(CommitteeMeeting(webcast=True, source_id=7, start_time=datetime.time(9),
            date=datetime.date.today() + datetime.timedelta(days=2)).video_embed_url)

    def test_template(self):
        html = render_to_string('video_embed.inc', {'url': 'https://example.com/?a=1&b=2'})
        self.assertIn('src="https://example.com/?a=1&amp;b=2"', html)
        self.assertIn('Watch the video', html)
        html = render_to_string('video_embed.inc', {'url': 'https://example.com/', 'audio': '1'})
        self.assertIn('Play the recording', html)


class StatementVideoTest(TestCase):

    PLAYER = 'https://parlvu.parl.gc.ca:443/Harmony/en/x/-1/5?Embedded=true&startposition=238&viewMode=3'

    def setUp(self):
        cache.clear()
        session = Session.objects.create(
            id='99-1', name='Test', start=datetime.date(2000, 1, 1), parliamentnum=99, sessnum=1)
        self.doc = Document.objects.create(document_type=Document.DEBATE, session=session,
            source_id=1, number='1', date=datetime.date(2026, 11, 27), video_id=7)
        for seq, (minute, words) in enumerate([(0, 300), (0, 3000), (0, 10), (5, 10), (5, 10)]):
            Statement.objects.create(document=self.doc, sequence=seq, slug=f's-{seq}', wordcount=words,
                wordcount_en=words, content_en='<p>Hi</p>', time=datetime.datetime(2026, 11, 27, 10, minute))

    def _get(self, slug='s-1', headers=None):
        resp = mock.Mock(status_code=302, headers=headers or {})
        with (mock.patch.object(parlvu.requests, 'get', return_value=resp),
              mock.patch.object(parlvu, 'fetch_player_data', side_effect=requests.Timeout)):
            return self.client.get(f'/debates/2026/11/27/{slug}/video/')

    def test_estimate(self):
        times = [s.estimate_start_time().strftime('%M:%S') for s in self.doc.statement_set.all()]
        # The third is limited by the next timestamp
        self.assertEqual(times, ['00:00', '02:00', '05:00', '05:00', '05:04'])

    def test_estimate_ignores_written_questions(self):
        self.doc.statement_set.filter(slug='s-0').update(written_question='R')
        self.assertEqual(
            self.doc.statement_set.get(slug='s-1').estimate_start_time().strftime('%M:%S'), '00:00')

    def test_pages_do_not_load_video_data(self):
        Document.objects.update(video_data={'starts': {}})
        with CaptureQueriesContext(connection) as queries:
            resp = self.client.get('/debates/2026/11/27/')
        self.assertContains(resp, 'data-has-video')
        # Once for the document itself, but not along with the statements
        for q in queries:
            if 'hansards_statement' in q['sql']:
                self.assertNotIn('video_data', q['sql'])

    def test_redirect(self):
        resp = self._get(headers={'Location': self.PLAYER})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp['Location'], 'https://parlvu.parl.gc.ca:443/Harmony/en/x/-1/5'
            '?Embedded=true&viewMode=3&startposition=20261127100200')

    def test_falls_back_to_start_of_video(self):
        for headers in ({}, {'Location': 'https://example.com/'}):
            self.assertEqual(self._get(headers=headers)['Location'], self.doc.video_embed_url)
        with mock.patch.object(parlvu.requests, 'get', side_effect=requests.Timeout):
            resp = self.client.get('/debates/2026/11/27/s-1/video/')
        self.assertEqual(resp['Location'], self.doc.video_embed_url)

    def test_not_found(self):
        self.assertEqual(self._get('nobody-1').status_code, 404)
        Document.objects.update(video_id=None)
        self.assertEqual(self._get().status_code, 404)

    def _start(self, slug, **captions):
        with mock.patch.object(parlvu, 'fetch_player_data', **captions) as m:
            url = parlvu.get_statement_player_url(
                self.doc.statement_set.get(slug=slug), self.PLAYER, audio='en')
        start = url.split('startposition=20261127')[1]
        return f'{start[:2]}:{start[2:4]}:{start[4:6]}', m.call_count

    def test_audio(self):
        data = ({}, {'en': 29, 'fr': 30, 'floor': 31})
        for query, expected in (('', '29'), ('?audio=floor', '31'), ('?audio=x', '29')):
            with (mock.patch.object(parlvu, 'get_player_url', return_value=self.PLAYER + '&globalstreamId=20'),
                  mock.patch.object(parlvu, 'fetch_player_data', return_value=data)):
                resp = self.client.get('/debates/2026/11/27/s-1/video/' + query)
            self.assertTrue(resp['Location'].endswith('&globalStreamId=' + expected))
            self.assertNotIn('globalstreamId=20', resp['Location'])

    def test_captions(self):
        words = [f'word{i}' for i in range(200)]
        for i, s in enumerate(self.doc.statement_set.all()):
            Statement.objects.filter(pk=s.pk).update(
                content_en='<p>%s</p>' % ' '.join(words[i * 40:(i + 1) * 40]))
        # One word per second, starting at 10:01:00
        begin = datetime.datetime(2026, 11, 27, 10, 1)
        captions = [(begin + datetime.timedelta(seconds=i), w) for i, w in enumerate(words)]
        # 40 words in, less the lead time
        self.assertEqual(self._start('s-1', return_value=({'en': captions}, {})), ('10:01:32', 1))
        # And now it's saved
        self.assertEqual(self._start('s-2', return_value=({'en': captions}, {})), ('10:02:12', 0))

    def _set_words(self):
        words = [f'word{i}' for i in range(200)]
        for i, s in enumerate(self.doc.statement_set.all()):
            Statement.objects.filter(pk=s.pk).update(
                content_en='<p>%s</p>' % ' '.join(words[i * 40:(i + 1) * 40]))
        begin = datetime.datetime(2026, 11, 27, 10, 1)
        return [(begin + datetime.timedelta(seconds=i), w) for i, w in enumerate(words)]

    def test_incomplete_captions_are_not_saved(self):
        captions = self._set_words()
        with mock.patch.object(parlvu, 'CAPTIONS_WAIT', datetime.timedelta(days=100000)):
            # Only half of the sitting. We can use that, but should look again later.
            self.assertEqual(self._start('s-1', return_value=({'en': captions[:100]}, {})), ('10:01:32', 1))
            self.doc.refresh_from_db()
            self.assertIsNone(self.doc.video_data)
            # One of two languages
            cache.clear()
            Document.objects.update(multilingual=True)
            self.doc.refresh_from_db()
            self._start('s-1', return_value=({'en': captions}, {}))
            self.doc.refresh_from_db()
            self.assertIsNone(self.doc.video_data)
            cache.clear()
            self._start('s-1', return_value=({'en': captions, 'fr': captions}, {}))
            self.doc.refresh_from_db()
            self.assertEqual(len(self.doc.video_data['starts']), 5)

    def test_changing_video_discards_data(self):
        captions = self._set_words()
        self._start('s-1', return_value=({'en': captions}, {}))
        self.assertEqual(self._start('s-1', return_value=({'en': captions}, {})), ('10:01:32', 0))
        Document.objects.update(video_id=8)
        self.doc.refresh_from_db()
        late = [(time + datetime.timedelta(minutes=1), w) for time, w in captions]
        self.assertEqual(self._start('s-1', return_value=({'en': late}, {})), ('10:02:32', 1))
        self.assertEqual(self._start('s-1', return_value=({'en': late}, {})), ('10:02:32', 0))

    def test_uses_spoken_language(self):
        words = [f'word{i}' for i in range(200)]
        for i, s in enumerate(self.doc.statement_set.all()):
            text = '<p data-originallang="%s">%s</p>' % (
                'fr' if i == 2 else 'en', ' '.join(words[i * 40:(i + 1) * 40]))
            Statement.objects.filter(pk=s.pk).update(content_en=text, content_fr=text)
        Document.objects.update(multilingual=True)
        self.doc.refresh_from_db()
        begin = datetime.datetime(2026, 11, 27, 10, 1)
        captions = {
            language: [(begin + datetime.timedelta(seconds=i + late), w) for i, w in enumerate(words)]
            for language, late in (('fr', 7), ('en', 0))
        }
        self.assertEqual(self._start('s-1', return_value=(captions, {})), ('10:01:32', 1))
        self.assertEqual(self._start('s-2', return_value=(captions, {})), ('10:02:19', 0))
        # Better the other language than nothing
        Document.objects.update(video_data=None)
        self.doc.refresh_from_db()
        del captions['en']
        self.assertEqual(self._start('s-1', return_value=(captions, {})), ('10:01:39', 1))

    def test_no_captions(self):
        with mock.patch.object(parlvu, 'CAPTIONS_WAIT', datetime.timedelta(days=100000)):
            self.assertEqual(self._start('s-1', return_value=({}, {})), ('10:02:00', 1))
            self.doc.refresh_from_db()
            self.assertIsNone(self.doc.video_data)
        with mock.patch.object(parlvu, 'CAPTIONS_WAIT', datetime.timedelta(days=-100000)):
            self.assertEqual(self._start('s-1', return_value=({}, {})), ('10:02:00', 1))
        self.assertEqual(self._start('s-1', return_value=({}, {})), ('10:02:00', 0))

    def test_captions_failure_is_not_saved(self):
        for error in (requests.Timeout, ValueError):
            cache.clear()
            self.assertEqual(self._start('s-1', side_effect=error), ('10:02:00', 1))
        self.doc.refresh_from_db()
        self.assertIsNone(self.doc.video_data)


class FindStartTimesTest(TestCase):

    def _find(self, gap):
        """Three statements, where the captions don't include the second"""
        begin = datetime.datetime(2026, 11, 27, 10)
        texts = [' '.join(f'{letter}{i}' for i in range(200)) for letter in 'abc']
        captions = [(begin + datetime.timedelta(seconds=i / 2.5), w) for i, w in enumerate(texts[0].split())]
        captions += [(begin + datetime.timedelta(seconds=80 + gap + i / 2.5), w)
            for i, w in enumerate(texts[2].split())]
        times = captions_module.find_start_times(texts, captions)
        return {n: round((t - begin).total_seconds()) for n, t in times.items()}

    def test_estimates_between_matches(self):
        self.assertEqual(self._find(80), {0: 0, 1: 80, 2: 160})

    def test_does_not_estimate_across_a_break(self):
        self.assertEqual(self._find(3600), {0: 0, 2: 3680})


class ReadCaptionsTest(TestCase):

    FR = '"fr":[{"Begin":"a","Content":"Un }] deux"},{"Begin":"b","Content":"é"}]'
    EN = '"EN":[{"Begin":"c","Content":"One"}]'

    def _read(self, page, languages=('en', 'fr'), size=7):
        page = page.encode()
        self.chunks = iter([page[i:i + size] for i in range(0, len(page), size)])
        captions, self.streams = parlvu.read_player_page(self.chunks, languages)
        return captions

    def test_streams(self):
        def stream(lang, id, enabled='true'):
            return '{"Lang":"%s","GlobalEssenceFormatId":%d,"Enabled":%s}' % (lang, id, enabled)
        self._read('var availableStreams = [%s]; ccItems:{}' % ','.join([
            stream('fl', 31), stream('fr', 30), stream('en', 29, 'false'), stream('en', 34), stream('fl', 25)]))
        self.assertEqual(self.streams, {'floor': 31, 'fr': 30, 'en': 34})
        self._read('ccItems:{}')
        self.assertEqual(self.streams, {})

    def test_reads_languages(self):
        page = 'x = { ccItems:{%s,%s}, Handouts: [] }' % (self.FR, self.EN)
        for size in (1, 7, 1000):
            captions = self._read(page, size=size)
            self.assertEqual({l: [c['Content'] for c in items] for l, items in captions.items()},
                {'fr': ['Un }] deux', 'é'], 'en': ['One']})

    def test_stops_early(self):
        page = 'ccItems: {%s, %s}, Handouts: []' % (self.FR, self.EN)
        self.assertEqual(list(self._read(page, ('fr',))), ['fr'])
        self.assertIn(b'"EN"', b''.join(self.chunks))
        self.assertEqual(list(self._read(page, ('en',))), ['en'])
        self._read(page)
        self.assertTrue(list(self.chunks))

    def test_missing_captions(self):
        self.assertEqual(list(self._read('ccItems:{"fr":[],%s}' % self.EN)), ['en'])
        self.assertEqual(self._read('ccItems:{}, Handouts'), {})
        for page in ('<html></html>', 'ccItems:{' + self.FR[:-5]):
            with self.assertRaises(ValueError):
                self._read(page)
