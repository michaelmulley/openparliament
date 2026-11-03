import logging

from django.conf import settings
from django.db import transaction
from django.http import HttpResponse, Http404
from django.views.generic import View

from parliament.text_analysis.corpora import LANGUAGES
from parliament.text_analysis.models import TextAnalysis

logger = logging.getLogger(__name__)

class TextAnalysisView(View):
    """Returns JSON text analysis data. Subclasses must define get_qs.

    Also generates the analyses in the site's other languages, so that a site
    with PARLIAMENT_GENERATE_TEXT_ANALYSIS off (e.g. on a read-only database)
    can show them."""

    corpus_name = 'default'
    expiry_days = None

    def get(self, request, **kwargs):
        if not settings.PARLIAMENT_GENERATE_TEXT_ANALYSIS:
            raise Http404
        try:
            analysis = self.get_analysis(request, settings.LANGUAGE_CODE, **kwargs)
        except IOError:
            raise Http404
        for lang in LANGUAGES:
            if lang != settings.LANGUAGE_CODE:
                # This language's analysis is done, so don't let a problem with another break it
                try:
                    with transaction.atomic():
                        self.get_analysis(request, lang, **kwargs)
                except FileNotFoundError:
                    # No background model for this corpus, as for some old committees; this
                    # language's would be a 404 too
                    pass
                except Exception:
                    logger.exception("Couldn't generate %s text analysis for %s", lang, request.path)
        return HttpResponse(analysis.probability_data_json, content_type='application/json')

    def get_key(self, request, **kwargs):
        return request.path

    def get_qs(self, request, **kwargs):
        raise NotImplementedError

    def get_corpus_name(self, request, **kwargs):
        return self.corpus_name

    def get_analysis(self, request, lang, **kwargs):
        return TextAnalysis.objects.get_or_create_from_statements(
            key=self.get_key(request, **kwargs),
            qs=self.get_qs(request, **kwargs),
            corpus_name=self.get_corpus_name(request, **kwargs),
            lang=lang,
            expiry_days=self.expiry_days
        )
