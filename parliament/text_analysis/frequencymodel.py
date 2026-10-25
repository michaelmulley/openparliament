#coding: utf-8

from collections import defaultdict
from heapq import nlargest
import itertools
from operator import itemgetter
import re

STOPWORDS = frozenset(["i", "me", "my", "myself", "we", "our", "ours", "ourselves",
    "you", "your", "yours", "yourself", "yourselves", "he", "him", "his", "himself",
    "she", "her", "hers", "herself", "it", "its", "itself", "they", "them", "their",
    "theirs", "themselves", "what", "which", "who", "whom", "this", "that", "these",
    "those", "am", "is", "are", "was", "were", "be", "been", "being", "have", "has",
    "had", "having", "do", "does", "did", "doing", "a", "an", "the", "and", "but", "if",
    "or", "because", "as", "until", "while", "of", "at", "by", "for", "with", "about",
    "against", "between", "into", "through", "during", "before", "after", "above",
    "below", "to", "from", "up", "down", "in", "out", "on", "off", "over", "under",
    "again", "further", "then", "once", "here", "there", "when", "where", "why", "how",
    "all", "any", "both", "each", "few", "more", "most", "other", "some", "such", "no",
    "nor", "not", "only", "own", "same", "so", "than", "too", "very", "s", "t", "can",
    "will", "just", "don", "should", "now", # this is the nltk stopwords list
    "it's", "we're", "we'll", "they're", "can't", "won't", "isn't", "don't", "he's",
    "she's", "i'm", "aren't", "government", "house", 'committee', 'would', 'speaker',
    'motion', 'mr', 'mrs', 'ms', 'member', 'minister', 'canada', 'members', 'time',
    'prime', 'one', 'parliament', 'us', 'bill', 'act', 'like', 'canadians', 'people',
    'said', 'want', 'could', 'issue', 'today', 'hon', 'order', 'party', 'canadian',
    'think', 'also', 'new', 'get', 'many', 'say', 'look', 'country', 'legislation',
    'law', 'department', 'two', 'day', 'days', 'madam', 'must', "that's", "okay",
    "thank", "really", "much", "there's", 'yes', 'no'
])

FRENCH_STOPWORDS = frozenset([
    "au", "aux", "avec", "ce", "ces", "dans", "de", "des", "du", "elle", "en", "et",
    "eux", "il", "ils", "je", "la", "le", "les", "leur", "lui", "ma", "mais", "me", "même",
    "mes", "moi", "mon", "ne", "nos", "notre", "nous", "on", "ou", "par", "pas", "pour",
    "qu", "que", "qui", "sa", "se", "ses", "son", "sur", "ta", "te", "tes", "toi", "ton",
    "tu", "un", "une", "vos", "votre", "vous", "à", "y", "été", "étant", "suis", "es",
    "est", "sommes", "êtes", "sont", "serai", "sera", "serons", "serez", "seront",
    "serais", "serait", "serions", "seriez", "seraient", "étais", "était", "étions",
    "étiez", "étaient", "fut", "sois", "soit", "soyons", "soyez", "soient", "ayant", "eu",
    "ai", "as", "avons", "avez", "ont", "aura", "aurons", "aurez", "auront", "aurais",
    "aurait", "aurions", "auriez", "auraient", "avais", "avait", "avions", "aviez",
    "avaient", "aie", "ait", "ayons", "ayez", "aient", # roughly the nltk stopwords list
    "cette", "cet", "celle", "celles", "celui", "ceux", "cela", "ceci", "ça", "dont",
    "où", "tout", "tous", "toute", "toutes", "aussi", "également", "plus", "moins",
    "très", "bien", "comme", "alors", "donc", "ainsi", "encore", "autre", "autres",
    "sans", "sous", "entre", "depuis", "avant", "après", "chez", "contre", "vers", "si",
    "non", "oui", "quand", "comment", "pourquoi", "lorsque", "parce", "puis", "déjà",
    "toujours", "jamais", "rien", "chaque", "quelque", "quelques", "beaucoup", "peu",
    "trop", "ici", "là", "aujourd'hui", "maintenant", "vraiment", "être", "avoir",
    "faire", "fait", "font", "dit", "dire", "va", "vont", "allons", "peut", "peuvent",
    "pouvons", "pourrait", "pourraient", "doit", "doivent", "devons", "devrait",
    "devraient", "faut", "veux", "veut", "voulons", "veulent", "pense", "pensons",
    "crois", "sais", "parle", "parler", "merci", "remercie", "d'accord", "est-ce", "effet",
    "gouvernement", "chambre", "comité", "président", "présidente", "monsieur",
    "madame", "mme", "député", "députée", "députés", "députées", "ministre", "premier",
    "première", "canada", "canadiens", "canadiennes", "canadien", "canadienne",
    "parlement", "projet", "loi", "lois", "motion", "gens", "temps", "fois", "jour",
    "jours", "pays", "deux", "honorable", "collègue", "collègues", "ordre", "parti",
    "question", "ministère", "nouveau", "nouvelle", "législation",
])

STOPWORDS_BY_LANG = {'en': STOPWORDS, 'fr': FRENCH_STOPWORDS}


r_punctuation = re.compile(r"[^\s\w0-9'’—-]", re.UNICODE)
r_whitespace = re.compile(r'[\s—]+')
# French elisions: l'économie, qu'il, jusqu'à
r_french_elision = re.compile(r"^(?:[cdjlmnst]|qu|jusqu|lorsqu|puisqu|quoiqu)['’]")
# French thousands separators: 30 000
r_french_thousands = re.compile(r'(?<=\d)\s(?=\d{3}\b)')

def strip_elision(word):
    return r_french_elision.sub('', word)

def text_token_iterator(text, lang='en', strip_elisions=False):
    text = text.lower().replace('\u2011', '-')  # non-breaking hyphen
    if lang == 'fr':
        text = r_french_thousands.sub('', text)
    text = r_punctuation.sub('', text)
    for word in r_whitespace.split(text):
        if strip_elisions:
            word = strip_elision(word)
        yield word

def statements_token_iterator(statements, lang='en', statement_separator=None, strip_elisions=False):
    for statement in statements:
        for x in text_token_iterator(statement.text_plain(lang), lang, strip_elisions):
            yield x
        if statement_separator is not None:
            yield statement_separator

def ngram_iterator(tokens, n=2):
    sub_iterators = itertools.tee(tokens, n)
    for i, iterator in enumerate(sub_iterators[1:]):
        for x in range(i + 1):
            # Advance the iterator i+1 times
            next(iterator, None)
    for words in zip(*sub_iterators):
        yield ' '.join(words)


class FrequencyModel(dict):
    """
    Given an iterable of strings, constructs an object mapping each string
    to the probability that a randomly chosen string will be it (that is, 
    # of occurences of string / # total number of items).
    """

    def __init__(self, items, min_count=1):
        counts = defaultdict(int)
        total_count = 0
        for item in items:
            if len(item) > 2 and '/' not in item:
                counts[item] += 1
                total_count += 1
        self.count = total_count
        total_count = float(total_count)
        self.update(
            (k, v / total_count) for k, v in counts.items() if v >= min_count
        )

    def __missing__(self, key):
        return float()

    def diff(self, other, min_ratio=None, stopwords=STOPWORDS):
        """
        Given another FrequencyModel, returns a FrequencyDiffResult containing the difference
        between the probability of a given word appears in this FrequencyModel vs the other
        background model.
        min_ratio: if it is e.g. 2, only include words that appears at least twice as often
        in this model vs the other model.
        """
        r = FrequencyDiffResult()
        for k, v in self.items():
            if k not in stopwords:
                if min_ratio and other[k] and (v / other[k] < min_ratio):
                    continue
                r[k] = self[k] - other[k]
        return r

    def item_count(self, key):
        return round(self[key] * self.count)

    def most_common(self, n=None):
        if n is None:
            return sorted(iter(self.items()), key=itemgetter(1), reverse=True)
        return nlargest(n, iter(self.items()), key=itemgetter(1))

    @classmethod
    def from_statement_qs(cls, qs, ngram=1, min_count=1, lang='en'):
        # Count l'économie as économie, but keep phrases like « chef de l'opposition » whole
        it = statements_token_iterator(qs.iterator(), lang, statement_separator='/',
                                       strip_elisions=(lang == 'fr' and ngram == 1))
        if ngram > 1:
            it = ngram_iterator(it, ngram)
        return cls(it, min_count=min_count)

class FrequencyDiffResult(dict):

    def __missing__(self, key):
        return float()

    def most_common(self, n=10):
        return nlargest(n, iter(self.items()), key=itemgetter(1))

class WordCounter(dict):
    
    def __init__(self, stopwords=STOPWORDS):
        self.stopwords = stopwords
        super(WordCounter, self).__init__(self)
    
    def __missing__(self, key):
        return 0
        
    def __setitem__(self, key, value):
        if key not in self.stopwords:
            super(WordCounter, self).__setitem__(key, value)

    def most_common(self, n=None):
        if n is None:
            return sorted(iter(self.items()), key=itemgetter(1), reverse=True)
        return nlargest(n, iter(self.items()), key=itemgetter(1))
        
class WordAndAttributeCounter(object):
    
    def __init__(self, stopwords=STOPWORDS):
        self.counter = defaultdict(WordAttributeCount)
        self.stopwords = stopwords
        
    def add(self, word, attribute):
        if word not in self.stopwords and len(word) > 2:
            self.counter[word].add(attribute)
        
    def most_common(self, n=None):
        if n is None:
            return sorted(iter(self.counter.items()), key=lambda x: x[1].count, reverse=True)
        return nlargest(n, iter(self.counter.items()), key=lambda x: x[1].count)
        
class WordAttributeCount(object):
    
    __slots__ = ('count', 'attributes')
    
    def __init__(self):
        self.attributes = defaultdict(int)
        self.count = 0
        
    def add(self, attribute):
        self.attributes[attribute] += 1
        self.count += 1
        
    def winning_attribute(self):
        return nlargest(1, iter(self.attributes.items()), key=itemgetter(1))[0][0]

