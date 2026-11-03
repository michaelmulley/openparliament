# Named date formats used in templates, e.g. {{ d|date:"LONG_DATE_FORMAT" }}.
# Every name here must also be defined in fr/formats.py: Django renders an
# undefined format name as if it were a literal format string.
LONG_DATE_FORMAT = 'F jS, Y'
LONG_MONTH_DAY_FORMAT = 'F jS'
WEEKDAY_MONTH_DAY_FORMAT = 'l, F jS'
WEEKDAY_DATE_FORMAT = 'l, F jS, Y'
ABBR_DATE_FORMAT = 'N jS, Y'
ABBR_MONTH_DAY_FORMAT = 'N j'
MONTH_DAY_TIME_FORMAT = 'F jS, P'
