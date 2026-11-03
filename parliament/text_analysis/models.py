import datetime
import json
from operator import itemgetter

from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ObjectDoesNotExist
from django.db import models
from django.template.defaultfilters import escapejs
from django.utils.safestring import mark_safe

from parliament.text_analysis.analyze import analyze_statements
from parliament.text_analysis.corpora import LANGUAGES

class TextAnalysisManager(models.Manager):

    def get_or_create_from_statements(self, key, qs, corpus_name,
            lang=settings.LANGUAGE_CODE, always_update=False, expiry_days=None):
        try:
            analysis = self.get(key=key, lang=lang)
            if analysis.expired:
                analysis.delete()
                analysis = TextAnalysis(key=key, lang=lang)
        except ObjectDoesNotExist:
            analysis = TextAnalysis(key=key, lang=lang)
        if always_update or not analysis.probability_data_json:
            # Set a cache value so we don't have multiple server process trying
            # to do the same calculations at the same time
            cache_key = 'text_analysis:%s:%s' % (lang, key)
            if (not cache.get(cache_key)) and qs.exists():
                cache.set(cache_key, True, 60)
                analysis.probability_data_json = json.dumps(analyze_statements(qs, corpus_name, lang))
                if expiry_days:
                    analysis.expires = datetime.datetime.now() + datetime.timedelta(days=expiry_days)
                analysis.save()
        return analysis

    def create_from_statements(self, key, qs, corpus_name, lang=settings.LANGUAGE_CODE):
        return self.get_or_create_from_statements(key, qs, corpus_name, lang, always_update=True)

    def get_wordcloud_js(self, key, lang=settings.LANGUAGE_CODE):
        current = {a.lang: a.probability_data_json for a in self.filter(key=key) if not a.expired}
        generate = settings.PARLIAMENT_GENERATE_TEXT_ANALYSIS and set(LANGUAGES) - set(current)
        if lang in current:
            js = 'OP.wordcloud.drawSVG(%s, wordcloud_opts);' % current[lang]
            if generate:
                # The view also generates the other languages' analyses
                js += ' $.get("%s");' % escapejs(key)
        elif generate:
            js = '$.getJSON("%s", function(data) { if (data) OP.wordcloud.drawSVG(data, wordcloud_opts); });' % escapejs(key)
        else:
            js = ''
        return mark_safe(js)

class TextAnalysis(models.Model):

    key = models.CharField(max_length=150, db_index=True, help_text="A URL to a view that calculates this object")
    lang = models.CharField(max_length=2)

    updated = models.DateTimeField(default=datetime.datetime.now)
    expires = models.DateTimeField(blank=True, null=True)

    probability_data_json = models.TextField()

    objects = TextAnalysisManager()

    class Meta:
        unique_together = [('key', 'lang')]
        verbose_name_plural = 'Text analyses'

    def __str__(self):
        return "%s (%s)" % (self.key, self.lang)

    @property
    def expired(self):
        return self.expires and self.expires < datetime.datetime.now()

    @property
    def probability_data(self):
        return json.loads(self.probability_data_json) if self.probability_data_json else None

    @property
    def top_word(self):
        d = self.probability_data
        if d is None:
            return
        onegrams = [w for w in d if w['text'].count(' ') == 0]
        if not onegrams:
            # e.g. a short meeting, where only a phrase stands out
            return None
        return max(onegrams, key=itemgetter('score'))['text']
