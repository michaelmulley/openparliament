import ast
import datetime
import gettext
import os
import re
import tempfile

from django.conf import settings
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.utils import translation

from parliament.core.models import Session, SittingDay
from parliament.core.templatetags.ours import strip_act
from parliament.formats.en import formats as en_formats
from parliament.formats.fr import formats as fr_formats
from parliament.core.views import next_sitting_context


class NextSittingContextTest(TestCase):

    def setUp(self):
        for d in (datetime.date(2026, 6, 18), datetime.date(2026, 9, 21),
                  datetime.date(2026, 9, 22), datetime.date(2026, 9, 25),
                  datetime.date(2026, 9, 28),
                  datetime.date(2026, 10, 5)):
            SittingDay.objects.create(date=d)

    def test_long_break(self):
        c = next_sitting_context(datetime.date(2026, 6, 18), today=datetime.date(2026, 9, 7))
        self.assertEqual(c['next_sitting'].date, datetime.date(2026, 9, 21))
        self.assertFalse(c['sitting_today'])
        self.assertTrue(c['next_sitting_far'])
        # Still prominent the day before the House returns
        c = next_sitting_context(datetime.date(2026, 6, 18), today=datetime.date(2026, 9, 20))
        self.assertTrue(c['next_sitting_far'])
        self.assertEqual(c['next_sitting'].when(datetime.date(2026, 9, 20)), 'tomorrow')

    def test_sitting_today_before_hansard_arrives(self):
        for today in (datetime.date(2026, 9, 21), datetime.date(2026, 9, 22)):
            c = next_sitting_context(datetime.date(2026, 6, 18), today=today)
            self.assertEqual(c['next_sitting'].date, today)
            self.assertTrue(c['sitting_today'])
            self.assertFalse(c['next_sitting_far'])

    def test_short_break(self):
        # Weekend: Friday's transcript is in, House is back Monday
        c = next_sitting_context(datetime.date(2026, 9, 25), today=datetime.date(2026, 9, 26))
        self.assertFalse(c['sitting_today'])
        self.assertFalse(c['next_sitting_far'])
        self.assertEqual(c['next_sitting'].when(datetime.date(2026, 9, 26)), 'on Monday')
        # A constituency week counts as a long break
        c = next_sitting_context(datetime.date(2026, 9, 25), today=datetime.date(2026, 9, 30))
        self.assertTrue(c['next_sitting_far'])

    def test_nothing_scheduled(self):
        c = next_sitting_context(datetime.date(2026, 10, 5), today=datetime.date(2026, 10, 6))
        self.assertIsNone(c['next_sitting'])
        self.assertFalse(c['sitting_today'])
        self.assertFalse(c['next_sitting_far'])

    def test_when_in_french(self):
        with translation.override('fr'):
            self.assertEqual(SittingDay(date=datetime.date(2026, 9, 28)).when(datetime.date(2026, 9, 26)), 'lundi')
            self.assertEqual(SittingDay(date=datetime.date(2026, 10, 5)).when(datetime.date(2026, 9, 26)), 'le lundi 5 octobre')


class StripActTest(SimpleTestCase):

    def test_titles(self):
        for title, short in [
            ('An Act to amend the Criminal Code', 'Amend the Criminal Code'),
            ('Building Canada Strong Act', 'Building Canada Strong'),
            ('Loi visant à bâtir un Canada fort', 'Bâtir un Canada fort'),
            ('Loi modifiant le Code criminel', 'Modifiant le Code criminel'),
            ("Loi sur l’abordabilité des carburants au Canada", 'Abordabilité des carburants au Canada'),
            ('Loi sur VIA Rail Canada', 'VIA Rail Canada'),
            ('Loi relative à la stratégie nationale', 'Relative à la stratégie nationale'),
            ('Loi de crédits no 1 pour 2026-2027', 'Loi de crédits no 1 pour 2026-2027'),
            ('Loi canadienne sur l’assurance médicaments', 'Loi canadienne sur l’assurance médicaments'),
        ]:
            self.assertEqual(strip_act(title), short)


class FrenchTranslationTest(SimpleTestCase):

    po_paths = [os.path.join(settings.LOCALE_PATHS[0], 'fr', 'LC_MESSAGES', domain + '.po')
                for domain in ('django', 'djangojs')]

    def _po_catalog(self, po_path):
        """The .po's entries keyed like GNUTranslations._catalog, plus the fuzzy keys."""
        with open(po_path, encoding='utf-8') as f:
            entries = f.read().split('\n\n')[1:]  # skip the header
        catalog, fuzzy = {}, set()
        for entry in entries:
            lines = entry.split('\n')
            fields, field = {}, None
            for line in lines:
                if line.startswith('"'):
                    fields[field] += ast.literal_eval(line)
                elif line and not line.startswith('#'):
                    field, value = line.split(' ', 1)
                    fields[field] = ast.literal_eval(value)
            key = fields.get('msgctxt', '') + '\x04' + fields['msgid'] if 'msgctxt' in fields else fields['msgid']
            if any(l.startswith('#,') and 'fuzzy' in l for l in lines):
                fuzzy.add(key)
            if 'msgid_plural' in fields:
                for field, value in fields.items():
                    if field.startswith('msgstr['):
                        catalog[(key, int(field[7:-1]))] = value
            else:
                catalog[key] = fields['msgstr']
        return catalog, fuzzy

    def test_po_fully_translated(self):
        for po_path in self.po_paths:
            catalog, fuzzy = self._po_catalog(po_path)
            self.assertEqual(fuzzy, set(), po_path)
            self.assertEqual([k for k, v in catalog.items() if not v], [], po_path)

    def test_mo_compiled_from_current_po(self):
        for po_path in self.po_paths:
            with open(po_path.replace('.po', '.mo'), 'rb') as f:
                mo_catalog = gettext.GNUTranslations(f)._catalog
            mo_catalog.pop('')  # header
            self.assertEqual(self._po_catalog(po_path)[0], mo_catalog, "Run compilemessages: " + po_path)

    def test_js_catalogs_compiled_from_current_mo(self):
        with tempfile.TemporaryDirectory() as tmp:
            with translation.override('en'):  # the command changes the active language
                call_command('compilejsi18n', outputdir=tmp, verbosity=0)
            for lang, _ in settings.LANGUAGES:
                path = os.path.join(lang, 'djangojs.js')
                with open(os.path.join(tmp, path), encoding='utf-8') as f:
                    current = f.read()
                with open(os.path.join(settings.STATICI18N_ROOT, 'jsi18n', path), encoding='utf-8') as f:
                    self.assertEqual(f.read(), current, "Run compilemessages: jsi18n/" + path)

    def test_format_modules_match(self):
        names = lambda m: {n for n in dir(m) if n.isupper()}
        self.assertEqual(names(en_formats), names(fr_formats) - {'TIME_FORMAT'})

    def test_code_uses_defined_formats(self):
        # Django renders an unknown format name as a literal format string
        defined = {n for n in dir(en_formats) if n.isupper()} | {'DATE_FORMAT', 'TIME_FORMAT'}
        for root, dirs, files in os.walk(settings.PROJ_ROOT):
            dirs[:] = [d for d in dirs if d not in ('static', 'locale')]
            for name in files:
                if not name.endswith(('.html', '.inc', '.txt', '.mjml', '.py')):
                    continue
                with open(os.path.join(root, name), encoding='utf-8') as f:
                    for used in re.findall(r'[\'"]([A-Z_]+_FORMAT)[\'"]', f.read()):
                        self.assertIn(used, defined, os.path.join(root, name))

    def test_session_name(self):
        session = Session(name='45th Parliament, 1st session', parliamentnum=45, sessnum=1)
        self.assertEqual(str(session), '45th Parliament, 1st session')
        with translation.override('fr'):
            self.assertEqual(str(session), '45e législature, 1re session')
