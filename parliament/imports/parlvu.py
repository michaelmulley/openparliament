"""Find the ParlVU video for each House debate.

ParlVU (parlvu.parl.gc.ca) is Parliament's video site. This uses the JSON
endpoint behind its calendar page, which isn't documented and could change.

Committee meetings don't need this: their ID on ourcommons.ca, which we already
save as CommitteeMeeting.source_id, is also their video ID.
"""
from collections.abc import Iterable, Iterator
import datetime
import json
import logging
import re
import time
from urllib.parse import parse_qsl, urlencode, urlsplit

from django.core.cache import cache
import requests

from parliament.hansards.models import Document, Statement
from .captions import find_start_times

logger = logging.getLogger(__name__)

# The -1 means all categories. There's a category for House sittings, but
# its ID is different for each session.
EVENTS_URL = ('https://parlvu.parl.gc.ca/Harmony/en/api/Data/GetContentEntityByYMD/'
    '{date:%Y%m%d}/-1?lastModifiedTime=20000101000000000')

PLAYER_HOST = 'parlvu.parl.gc.ca'

STREAMS_RE = re.compile(rb'availableStreams = (\[.*?\]);')
# In the page: ccItems:{"fr":[{"Begin":"...","End":"...","Content":"..."},...],"en":[...]}
CAPTIONS_RE = re.compile(rb'ccItems:\s*\{')
CAPTIONS_LANGUAGE_RE = re.compile(rb'\s*,?\s*"(\w+)"\s*:\s*\[')
CAPTIONS_LIST_END_RE = re.compile(rb'\}\s*\]')
CAPTIONS_END_RE = re.compile(rb'\s*\}')
# Someone's waiting for this, so give up (in seconds) rather than take too long
CAPTIONS_TIMEOUT = 8
# If there are no captions this long after the event, stop looking for them
CAPTIONS_WAIT = datetime.timedelta(days=7)
# Until then, captions are incomplete if we can't find at least this share of the statements
MIN_SHARE_FOUND = 0.8
# How long to use incomplete data before checking for more (in seconds)
INCOMPLETE_DATA_TIMEOUT = 60 * 30
# Start slightly early, since captions lag behind and matches can be a few seconds off
LEAD_TIME = datetime.timedelta(seconds=8)

# There don't seem to be any videos of the House before this
FIRST_VIDEO_DATE = datetime.date(2006, 9, 1)

# Anchored at the start, to skip "Question Period for HoC Sitting No. 175"
SITTING_TITLE_RE = re.compile(r'^HoC Sitting No\.\s*([\w-]+)', re.I)


def get_player_url(embed_url: str) -> str | None:
    """The URL of ParlVU's own player, which can start at a given time (see get_statement_player_url).

    embed_url is from get_video_embed_url. It redirects to ParlVU, but drops any start time
    we give it, so we have to follow the redirect ourselves. Returns None if we can't."""
    cache_key = 'parlvu-player:' + embed_url
    player_url = cache.get(cache_key)
    if player_url:
        return player_url
    try:
        resp = requests.get(embed_url, allow_redirects=False, timeout=10)
    except requests.RequestException as e:
        logger.warning("Could not get player for %s: %r", embed_url, e)
        return None
    player_url = resp.headers.get('Location', '')
    parts = urlsplit(player_url)
    if parts.scheme != 'https' or parts.hostname != PLAYER_HOST:
        logger.warning("Unexpected response for %s: %s %s", embed_url, resp.status_code, player_url)
        return None
    cache.set(cache_key, player_url, 60 * 60 * 24)
    return player_url


def read_streams(page: bytes) -> dict[str, int]:
    """Gets the IDs of the audio streams from the source of a ParlVU player page.

    There's one for each language and one for the floor, meaning whatever's being spoken.
    The IDs depend on when the video was made."""
    match = STREAMS_RE.search(page)
    streams = {}
    for stream in json.loads(match.group(1)) if match else []:
        audio = {'fl': 'floor'}.get(stream['Lang'], stream['Lang'])
        # The first is the best quality. Audio-only versions come last.
        if stream['Enabled']:
            streams.setdefault(audio, stream['GlobalEssenceFormatId'])
    return streams


def read_player_page(chunks: Iterable[bytes],
        languages: Iterable[str]) -> tuple[dict[str, list[dict]], dict[str, int]]:
    """Reads the source of a ParlVU player page until it has all the captions in the given
    languages. Returns them by language, without any that are missing or empty, and the audio streams.

    The captions are most of the page, one language after the other. Stopping when we
    have what we need avoids downloading the rest."""
    found = {}
    page = bytearray()
    pos = None
    for chunk in chunks:
        page += chunk
        if pos is None:
            match = CAPTIONS_RE.search(page)
            if not match:
                continue
            pos = match.end()
        while match := CAPTIONS_LANGUAGE_RE.match(page, pos):
            captions = None
            if page[match.end():match.end() + 1] == b']':
                captions, end = [], match.end() + 1
            else:
                for list_end in CAPTIONS_LIST_END_RE.finditer(page, match.end()):
                    try:
                        captions = json.loads(page[match.end() - 1:list_end.end()])
                    except ValueError:
                        continue # That was inside a caption
                    end = list_end.end()
                    break
            if captions is None:
                break # We don't have the whole list yet
            language = match.group(1).decode().lower()
            if captions and language in languages:
                found[language] = captions
            pos = end
            if len(found) == len(languages):
                return found, read_streams(page)
        if CAPTIONS_END_RE.match(page, pos):
            return found, read_streams(page)
    raise ValueError("Could not find the captions in the ParlVU page")


def _limit_time(chunks: Iterable[bytes], seconds: float) -> Iterator[bytes]:
    deadline = time.monotonic() + seconds
    for chunk in chunks:
        if time.monotonic() > deadline:
            raise requests.Timeout("Took too long to download captions")
        yield chunk


def fetch_player_data(player_url: str,
        languages: Iterable[str]) -> tuple[dict[str, list[tuple]], dict[str, int]]:
    """Returns captions, as {language: [(time, text), ...]}, and audio streams."""
    with requests.get(player_url, stream=True, timeout=5) as resp:
        resp.raise_for_status()
        captions, streams = read_player_page(
            _limit_time(resp.iter_content(64 * 1024), CAPTIONS_TIMEOUT), languages)
    return {
        language: [(datetime.datetime.fromisoformat(c['Begin'][:19]), c['Content']) for c in items]
        for language, items in captions.items()
    }, streams


def _get_spoken_language(statement: Statement) -> str:
    match = re.search(r'data-originallang="(en|fr)"', statement.content_en)
    return match.group(1) if match else 'en'


def import_video_data(document: Document, player_url: str) -> dict:
    """Uses the captions to find when each statement starts in the video, and saves that
    as document.video_data, along with the IDs of the audio streams:

        {"video_id": 13721468, "starts": {statement slug: ISO time},
            "streams": {"en": 29, "fr": 30, "floor": 31}}

    video_id is document.video_id, to detect if that's changed since.

    For recent videos, captions might still be added. If they look incomplete, this returns
    what it found but only caches it briefly. Returns an empty dict if we can't get anything."""
    cache_key = f'parlvu-data:{document.pk}:{document.video_id}:{document.last_imported}'.replace(' ', 'T')
    cached = cache.get(cache_key)
    if cached is not None:
        return cached
    languages = ('en', 'fr') if document.multilingual else ('en',)
    try:
        captions, streams = fetch_player_data(player_url, languages)
    except (requests.RequestException, ValueError, KeyError, TypeError) as e:
        logger.warning("Could not get video data for %s: %r", document, e)
        cache.set(cache_key, {}, 60 * 5)
        return {}

    statements = list(document.statement_set.order_by('sequence'))
    starts_by_language = {
        language: find_start_times([s.text_plain(language) for s in statements], items)
        for language, items in captions.items()
    }
    starts = {}
    for i, statement in enumerate(statements):
        # Prefer captions in the language that was spoken. The others are of the
        # interpreter, who can be several seconds behind.
        spoken = _get_spoken_language(statement)
        for language in sorted(starts_by_language, key=lambda l: l != spoken):
            if i in starts_by_language[language]:
                starts[statement.slug] = starts_by_language[language][i].isoformat(timespec='seconds')
                break

    data = {'video_id': document.video_id, 'starts': starts, 'streams': streams}
    spoken_slugs = [s.slug for s in statements if not s.written_question]
    complete = (all(language in captions for language in languages)
        and sum(slug in starts for slug in spoken_slugs) >= len(spoken_slugs) * MIN_SHARE_FOUND)
    if complete or document.date <= datetime.date.today() - CAPTIONS_WAIT:
        document.video_data = data
        Document.objects.filter(pk=document.pk).update(video_data=data)
    else:
        cache.set(cache_key, data, INCOMPLETE_DATA_TIMEOUT)
    return data


def get_statement_player_url(statement: Statement, player_url: str, audio: str) -> str:
    """The player, starting at this statement. audio is 'en', 'fr', or 'floor' (as spoken)."""
    document = statement.document
    data = document.video_data
    if data is None or data.get('video_id') != document.video_id:
        data = import_video_data(document, player_url)

    start = data.get('starts', {}).get(statement.slug)
    if start:
        start = datetime.datetime.fromisoformat(start) - LEAD_TIME
    else:
        start = statement.estimate_start_time()
    params = {'startposition': start.strftime('%Y%m%d%H%M%S')} # Local (Ottawa) time

    stream = data.get('streams', {}).get(audio)
    if stream:
        params['globalStreamId'] = stream

    parts = urlsplit(player_url)
    replaced = {k.lower() for k in params}
    query = [(k, v) for k, v in parse_qsl(parts.query) if k.lower() not in replaced]
    return parts._replace(query=urlencode(query + list(params.items()))).geturl()


def _normalize_sitting(number: str) -> tuple[str, str]:
    """Our sitting 37A or 128-A can be A-37 or A-128 on ParlVU."""
    digits = ''.join(re.findall(r'\d', number)).lstrip('0')
    letters = ''.join(re.findall(r'[a-z]', number.lower()))
    return digits, letters


def find_sitting_video_id(events: list[dict], number: str) -> int | None:
    """Given ParlVU's events for a single day, returns the video ID of the House sitting."""
    sittings = []
    for event in events:
        match = SITTING_TITLE_RE.search(event.get('Title') or '')
        if match and str(event.get('ForeignKey') or '').isdigit():
            sittings.append((match.group(1), int(event['ForeignKey'])))

    for sitting_number, video_id in sittings:
        if _normalize_sitting(sitting_number) == _normalize_sitting(number):
            return video_id

    if len(sittings) == 1:
        # Numbers occasionally disagree, but it's the only sitting that day
        logger.info("Using ParlVU sitting %s for our sitting %s", sittings[0][0], number)
        return sittings[0][1]
    return None


def fetch_events(date: datetime.date) -> list[dict]:
    resp = requests.get(EVENTS_URL.format(date=date), timeout=30)
    resp.raise_for_status()
    return resp.json()['ContentEntityDatas'] or []


def import_debate_videos(since: datetime.date = FIRST_VIDEO_DATE, delay: float = 0.5) -> int:
    """Fills in the video ID of debates that don't have one, newest first.

    Returns the number of videos found."""
    found = 0
    debates = Document.debates.filter(video_id__isnull=True, date__gte=since).order_by('-date')
    for pk, date, number in list(debates.values_list('pk', 'date', 'number')):
        try:
            video_id = find_sitting_video_id(fetch_events(date), number)
        except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError) as e:
            logger.warning("Could not get ParlVU events for %s: %r", date, e)
            video_id = None
        if video_id:
            Document.objects.filter(pk=pk).update(video_id=video_id)
            found += 1
        time.sleep(delay)
    return found
