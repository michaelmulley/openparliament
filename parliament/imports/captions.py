"""Work out when each statement in a transcript starts, using ParlVU's closed captions.

The captions are roughly what was said and Hansard is a cleaned-up version of it, so this finds short
runs of words that appear exactly once in each, keeps those that are in the same order in
both, and uses them to convert positions in the transcript to times.
"""
import bisect
import datetime
import re
import unicodedata

RUN_LENGTH = 4
WORDS_PER_SECOND = 2.5
# If the closest match is further from the start of a statement than this, don't trust it
MAX_WORDS_AWAY = 75
# Between two matches, allow for speech this many times slower than usual, plus this many
# seconds. If there's more time than that, there was probably a break in the proceedings.
MAX_SLOWDOWN = 2
MAX_PAUSE = 60
# With fewer matches than this, it's probably not a recording of this transcript
MIN_MATCHES = 20


def get_words(text: str) -> list[str]:
    text = unicodedata.normalize('NFKD', text.lower().replace('’', "'"))
    return re.findall(r'[a-z0-9]+', ''.join(c for c in text if not unicodedata.combining(c)))


def _unique_runs(words: list[str]) -> dict[tuple, int]:
    runs = {}
    for i in range(len(words) - RUN_LENGTH + 1):
        run = tuple(words[i:i + RUN_LENGTH])
        runs[run] = -1 if run in runs else i
    return {run: i for run, i in runs.items() if i >= 0}


def _longest_increasing(pairs: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Given pairs sorted by first item, the longest subset where the second also increases."""
    tails, tail_indexes, previous = [], [], []
    for i, (_, value) in enumerate(pairs):
        pos = bisect.bisect_left(tails, value)
        previous.append(tail_indexes[pos - 1] if pos else None)
        tails[pos:pos + 1] = [value]
        tail_indexes[pos:pos + 1] = [i]
    result = []
    i = tail_indexes[-1] if tail_indexes else None
    while i is not None:
        result.append(pairs[i])
        i = previous[i]
    return result[::-1]


def find_start_times(texts: list[str],
        captions: list[tuple[datetime.datetime, str]]) -> dict[int, datetime.datetime]:
    """Given the text of each statement and the time and text of each caption, both in order,
    returns the start times we could find, as {index in texts: time}."""
    words, starts = [], []
    for text in texts:
        starts.append(len(words))
        words.extend(get_words(text))
    caption_words, caption_times = [], []
    for time, text in captions:
        for word in get_words(text):
            caption_words.append(word)
            caption_times.append(time)

    caption_runs = _unique_runs(caption_words)
    matches = _longest_increasing(sorted(
        (i, caption_runs[run]) for run, i in _unique_runs(words).items() if run in caption_runs))
    if len(matches) < MIN_MATCHES:
        return {}
    positions = [m[0] for m in matches]

    result = {}
    for n, start in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(words)
        # The first match at or after the start of the statement
        m = bisect.bisect_left(positions, start)
        if m < len(positions) and positions[m] < min(end, start + MAX_WORDS_AWAY):
            result[n] = (caption_times[matches[m][1]]
                - datetime.timedelta(seconds=(positions[m] - start) / WORDS_PER_SECOND))
        elif 0 < m < len(positions):
            # Otherwise, it's somewhere between the matches on either side. If there was a
            # break between them, we can't tell which side of it this is on.
            before, after = caption_times[matches[m - 1][1]], caption_times[matches[m][1]]
            words_between = positions[m] - positions[m - 1]
            max_seconds = words_between / WORDS_PER_SECOND * MAX_SLOWDOWN + MAX_PAUSE
            if (after - before).total_seconds() <= max_seconds:
                result[n] = before + (after - before) * ((start - positions[m - 1]) / words_between)
    return result
