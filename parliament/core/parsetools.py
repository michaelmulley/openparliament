import re, unicodedata, decimal
import datetime

r_politicalpost = re.compile(r'(Minister|Leader|Secretary|Solicitor|Attorney|Speaker|Deputy |Soliciter|Chair |Parliamentary|President |for )')
r_honorific = re.compile(r'^(Mr\.?|Mrs\.?|Ms\.?|Miss\.?|Hon\.?|Right Hon\.|The|A|An\.?|Some|M\.|One|Santa|Acting|L\'hon\.|Assistant|Mme)\s(.+)$', re.DOTALL | re.UNICODE)
r_notamember = re.compile(r'^(The|A|Some|Acting|Santa|One|Assistant|An\.?|Le|La|Une|Des|Voices)\s')
r_mister = re.compile(r'^(Mr|Mrs|Ms|Miss|Hon|Right Hon|M|Mme)\.?\s+')
r_parens = re.compile(r'\s*\(.+\)\s*$')
# Titles before a person's name, as in "Dr. Jane Smith" or "LGen Jane Smith", in
# English and French: courtesy, academic and religious titles; military and RCMP
# ranks; and other roles that witnesses appear under. ("Cam", the French rear
# admiral, is left out: in English it's usually a first name.)
r_name_title = re.compile(r"""^(?:
    Mr|Mrs|Ms|Miss|M|Mme|Mlle|Me|Dr|Dre|Prof|Professor|Hon|L.hon|Right\sHon|Le\strès\shon|
    H\.E|S\.E|S\.Em|Rev|Rév|Father|Sister|
    Gen|Gén|LGen|Lgén|MGen|Mgén|BGen|Bgén|Col|Colonel|LCol|Lcol|Maj|Capt|Lt|LCdr|Cmdre|
    Adm|VAdm|Vam|RAdm|CPO\s\d|PM\s\d|Sgt|S/Sgt|Serg|Sgt-dét|S\.é\.-m|Cpl|MCpl|Sdt|
    Commr|D/Commr|A/Commr|D/Comm|Comm|S\.-comm|S/comm|Supt|C/Supt|S/Supt|Surint|
    Insp|S/Insp|Inspector|Insp-dét|Dét|Cst|C/Cst|
    Chief|D/Chief|Grand\sChief|Chef|Grand\s[Cc]hef|Senator|Judge
    )\.?\s+""", re.VERBOSE)

def time(hour, minute):
    if hour >= 24:
        hour = hour % 24 # no, really. the house of commons is so badass they meet at 25 o'clock
    return datetime.time(hour=hour, minute=minute)

def time_to_datetime(hour, minute, date):
    """Given hour, minute, and a datetime.date, returns a datetime.datetime.

    Necessary to deal with the occasional wacky 25 o'clock timestamps in Hansard.
    """
    if hour < 24:
        return datetime.datetime.combine(date, datetime.time(hour=hour, minute=minute))
    else:
        return datetime.datetime.combine(
            date + datetime.timedelta(days=hour//24),
            datetime.time(hour=hour % 24, minute=minute)
        )

def removeAccents(s: str) -> str:
    nkfd_form = unicodedata.normalize('NFKD', str(s))
    return "".join([c for c in nkfd_form if not unicodedata.combining(c)])
    
def stripHonorific(s):
    for hon in ('The Honourable ', 'The Right Honourable ', 'The Rt. ', 'The '):
        s = s.replace(hon, '')
    return re.sub(r'^[A-Z][a-z]+\. ', '', s)
    
def titleIfNecessary(s):
    if not re.search(r'[a-z]', s):
        s = s.title()
    return s
    
r_hasText = re.compile(r'\S', re.UNICODE)
def getText(tag):
    return ''.join(tag.findAll(text=r_hasText))

r_extraWhitespace = re.compile(r'\s\s*', re.UNICODE)    
def tameWhitespace(s):
    return re.sub(r_extraWhitespace, ' ', s.replace("\n", ' '))
    
def sane_quotes(s):
    return s.replace('``', '"').replace("''", '"')
    
def slugify(s, allow_numbers=False):
    if allow_numbers:
        pattern = r'[^a-zA-Z0-9]'
    else:
        pattern = r'[^a-zA-Z]'
    s = re.sub(pattern, '-', removeAccents(s.strip().lower()))
    return re.sub(r'--+', '-', s)

def normalizeName(s):
    return tameWhitespace(removeAccents(stripHonorific(s).lower())).strip().replace("\u2019", "'")

def munge_date(date):
    if date.count('0000') > 0:
        return None
    elif date == '':
        return None
    elif date == '&nbsp;':
        return None
    else:
        return date

def munge_decimal(num):
    try:
        return decimal.Decimal(num.replace(',', ''))
    except (ValueError, decimal.InvalidOperation):
        return decimal.Decimal(0)

def munge_int(num):
    num = re.sub(r'\D', '', num)
    if num == '':
        return None
    else:
        return int(num)

def munge_time(time):
    match = re.search(r'(\d\d:\d\d:\d\d)', time)
    if match:
        return match.group(1)
    else:
        return None

def munge_postcode (code):
    if code:
        code = code.upper()
        if len(code) == 6: # Add a space if there isn't one
            code = code[:3] + ' ' + code[3:]
        if re.search(r'^[ABCEGHJKLMNPRSTVXYZ]\d[A-Z] \d[A-Z]\d$', code):
            return code
    return None
    
def none_to_empty(s):
    return s if s is not None else ''
    
def etree_extract_text(elem):
    text = ''
    for x in elem.getiterator():
        if text and x.tag in ('Para', 'P', 'p'):
            text += "\n\n"
        text += (none_to_empty(x.text) + none_to_empty(x.tail)).replace("\n", ' ')
    return text