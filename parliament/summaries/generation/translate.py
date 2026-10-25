"""Machine translation of finished summaries into French."""
import copy
import datetime
import json
import logging

from django.db.models import Q
from django.urls import resolve
from django.utils import translation
from django.utils.translation import gettext as _

from parliament.bills.models import Bill
from parliament.core.models import Party
from parliament.hansards.models import Document
from parliament.summaries.llm import LLMProviderError
from parliament.summaries.models import Summary
from parliament.summaries.prompts import translate_prompt, translation_input, translation_problems

from .utils import LinkError, call_llm, retry

logger = logging.getLogger(__name__)


def _glossary(summary: Summary) -> dict[str, str]:
    """Official French versions of names that may appear in the summary: party names,
    plus the sitting's Hansard headings or the bill's titles."""
    glossary = {p.short_name_en: p.short_name_fr for p in Party.objects.all()
                if p.short_name_fr and p.short_name_fr != p.short_name_en}
    kwargs = resolve(summary.identifier).kwargs
    if summary.summary_type == 'hansard_topics':
        doc = Document.debates.get(date=datetime.date(int(kwargs['year']), int(kwargs['month']), int(kwargs['day'])))
        for level in ('h1', 'h2', 'h3'):
            for en, fr in doc.statement_set.values_list(level + '_en', level + '_fr').distinct():
                if en and fr:
                    glossary[en] = fr
        # The labels get_hansard_sections uses for some sections
        for label in ('Question Period', 'Adjournment Debates', 'Statements by Members'):
            with translation.override('fr'):
                glossary[label] = _(label)
    else:
        bill = Bill.objects.get(session_id=kwargs['session_id'], number=kwargs['bill_number'])
        for en, fr in ((bill.name_en, bill.name_fr), (bill.short_title_en, bill.short_title_fr)):
            if en and fr:
                glossary[en] = fr
    return glossary


def summary_json_strings(sections: list[dict]) -> list[tuple[tuple, str]]:
    """The text in a hansard_topics summary, as (path, string) pairs."""
    r = []
    for i, section in enumerate(sections):
        for key in ('display_heading', 'summary_text'):
            if section.get(key):
                r.append(((i, key), section[key]))
        for j, chunk in enumerate(section.get('summary_chunks', [])):
            r.append(((i, 'summary_chunks', j), chunk))
        for j, (topic, _slug) in enumerate(section.get('subheds', [])):
            r.append(((i, 'subheds', j, 0), topic))
    return r


@retry(2, (LinkError, json.JSONDecodeError, KeyError, ValueError, LLMProviderError))
def _translate_strings(strings: list[str], glossary: dict[str, str]) -> tuple[list[str], list[dict]]:
    prompt = translate_prompt(sorted(glossary.items()))
    text = translation_input(strings)
    resp, meta = call_llm(prompt, text)
    meta['tag'] = 'translate - fr'
    translations, problems = translation_problems(resp, text)
    if len(problems) == len(strings):
        raise next(iter(problems.values()))
    metadata = [meta]
    if problems:
        # Usually a mangled link in one string; send just those strings again
        redo = sorted(problems)
        retranslated, redo_meta = _translate_strings([strings[i] for i in redo], glossary)
        for i, t in zip(redo, retranslated):
            translations[i] = t
        metadata += redo_meta
    return translations, metadata


def translation_task(summary: Summary) -> tuple[list[tuple[tuple, str]], list[str], dict[str, str]]:
    """What translating a summary involves: its text as (path, string) pairs, the
    strings to send to the LLM, and the glossary."""
    glossary = _glossary(summary)
    if summary.summary_json_en:
        pairs = summary_json_strings(summary.summary_json_en)
    else:
        pairs = [((), summary.summary_text_en)]
    # Strings that are just an official name don't need the LLM
    to_translate = list(dict.fromkeys(s for _path, s in pairs if s not in glossary))
    return pairs, to_translate, glossary


def translate_summary(summary: Summary) -> None:
    """Fills in summary_text_fr or summary_json_fr."""
    pairs, to_translate, glossary = translation_task(summary)
    translations, metadata = {}, []
    if to_translate:
        translated, metadata = _translate_strings(to_translate, glossary)
        translations = dict(zip(to_translate, translated))

    if summary.summary_json_en:
        result = copy.deepcopy(summary.summary_json_en)
        for path, s in pairs:
            target = result
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = glossary.get(s) or translations[s]
        summary.summary_json_fr = result
    else:
        summary.summary_text_fr = translations[summary.summary_text_en]
    summary.metadata = (summary.metadata if isinstance(summary.metadata, list) else [summary.metadata]) + metadata
    summary.save(update_fields=['summary_text_fr', 'summary_json_fr', 'metadata'])


def translate_pending_summaries(limit: int | None = None) -> None:
    """Translates current summaries that don't have French yet, newest first."""
    pending = (Summary.objects.exclude(summary_type__contains='_archived_')
               .filter(Q(summary_json_en__isnull=False, summary_json_fr__isnull=True)
                       | (~Q(summary_text_en='') & Q(summary_text_fr='')))
               .order_by('-latest_statement_date'))
    for summary in pending[:limit]:
        try:
            translate_summary(summary)
        except Exception as e:
            logger.exception(f"Error translating {summary}: {e}")
