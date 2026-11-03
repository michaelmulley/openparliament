import datetime, re

from django import template
from django.utils.dates import MONTHS
from django.utils.html import conditional_escape
from django.utils.safestring import mark_safe
from django.utils.text import capfirst
from django.utils.translation import gettext as _, ngettext, pgettext

from parliament.core.models import PROVINCE_LOOKUP

register = template.Library()

@register.filter(name='expand_province')
def expand_province(value):
    return PROVINCE_LOOKUP.get(value, None)
    
def _by_gender(pol, female, male, other):
    return female if pol.gender == 'F' else male if pol.gender == 'M' else other

@register.filter(name='heshe')
def heshe(pol):
    return _by_gender(pol, pgettext('subject pronoun', 'She'),
        pgettext('subject pronoun', 'He'), pgettext('subject pronoun', 'He/she'))
        
@register.filter(name='hisher')
def hisher(pol, noun_gender='m'):
    # French possessives agree with the noun, not the politician, so templates
    # pass "f" when the French translation's noun is feminine.
    if noun_gender == 'f':
        return _by_gender(pol, pgettext('possessive, French feminine noun', 'Her'),
            pgettext('possessive, French feminine noun', 'His'),
            pgettext('possessive, French feminine noun', 'Their'))
    return _by_gender(pol, pgettext('possessive', 'Her'),
        pgettext('possessive', 'His'), pgettext('possessive', 'Their'))
        
@register.filter(name='himher')
def himher(pol):
    return _by_gender(pol, pgettext('object pronoun', 'Her'),
        pgettext('object pronoun', 'Him'), pgettext('object pronoun', 'Them'))
        
@register.filter(name='mp_title')
def mp_title(pol):
    # "MP" in English, gendered in French
    return _by_gender(pol, pgettext('female MP', 'MP'),
        pgettext('male MP', 'MP'), pgettext('MP of unspecified gender', 'MP'))

@register.filter(name='mrms')
def mrms(pol):
    if pol.gender == 'M':
        return 'Mr.'
    elif pol.gender == 'F':
        return 'Ms.'
    else:
        return 'Mr./Ms.'
        
@register.filter(name='month_num')
def month_num(month):
    return capfirst(MONTHS[month])
    
# French equivalents: "Loi modifiant…" → "Modifiant…", "Loi visant à bâtir…" → "Bâtir…",
# "Loi sur la protection…" → "Protection…". Others, like "Loi de crédits no 1", stay as they are.
r_french_act = re.compile(r"^Loi\s+(?:visant à |sur (?:la |le |les |l['’])?|(?=\w+ant\b|relati(?:f|ve)\b))")

@register.filter(name='strip_act')
def strip_act(value):
    value = re.sub(r'An Act (to )?([a-z])', lambda m: m.group(2).upper(), value)
    value = re.sub(r' Act$', '', value)
    stripped = r_french_act.sub('', value)
    if stripped != value:
        value = stripped[:1].upper() + stripped[1:]
    return value
    
@register.filter(name='time_since')
def time_since(value):
    today = datetime.date.today()
    days_since = (today - value).days
    if value > today or days_since == 0:
        return _('Today')
    elif days_since == 1:
        return _('Yesterday')
    elif days_since == 2:
        return _('Two days ago')
    elif days_since == 3:
        return _('Three days ago')
    elif days_since < 7:
        return _('This week')
    elif days_since < 14:
        return _('A week ago')
    elif days_since < 21:
        return _('Two weeks ago')
    elif days_since < 28:
        return _('Three weeks ago')
    elif days_since < 45:
        return _('A month ago')
    elif days_since < 75:
        return _('Two months ago')
    elif days_since < 105:
        return _('Three months ago')
    else:
        return _('More than three months ago')
        
@register.filter(name='english_list')
def english_list(value):
    if not type(value) == list:
        raise Exception("Tag english_list takes a list as argument")
    if len(value) == 1:
        return "%s" % value[0]
    elif len(value) == 0:
        return ''
    elif len(value) == 2:
        return _("%(first)s and %(last)s") % {'first': value[0], 'last': value[1]}
    else:
        return _("%(first)s, and %(last)s") % {'first': ', '.join(value[0:-1]), 'last': value[-1]}
        
@register.filter(name='list_prefix')
def list_prefix(value, arg):
    return ["%s%s" % (arg, i) for i in value]
    
@register.filter(name='list_filter')
def list_filter(value, arg):
    return [x for x in value if x != arg]

@register.filter(name='round')
def roundfilter(value, arg):
    return round(value, int(arg))

@register.filter(name='friendly_minutes')
def friendly_minutes(mins):
    if mins <= 45:
        return _('%(mins)s minutes') % {'mins': mins}
    hours = round(mins / 60)
    return ngettext('%(hours)s hour', '%(hours)s hours', hours) % {'hours': hours}

@register.filter(name="markdown_links")
def markdown_links(text):
    """
    Process Markdown, but only links and bold to prevent unexpected results.
    """
    text = conditional_escape(text)
    text = re.sub(r'\[(.*?)\]\((/.*?)\)', r'<a href="\2">\1</a>', text)
    # Also convert Markdown bolded text
    text = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', text)
    return mark_safe(text)