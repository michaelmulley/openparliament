
'use strict';
{
  const globals = this;
  const django = globals.django || (globals.django = {});

  
  django.pluralidx = function(n) {
    const v = (n == 0 || n == 1) ? 0 : n != 0 && n % 1000000 == 0 ? 1 : 2;
    if (typeof v === 'boolean') {
      return v ? 1 : 0;
    } else {
      return v;
    }
  };
  

  /* gettext library */

  django.catalog = django.catalog || {};
  
  const newcatalog = {
    "%(count)s results": "%(count)s r\u00e9sultats",
    "%(name)s on %(topic)s": "%(name)s sur %(topic)s",
    "%s more paragraph": [
      "%s paragraphe de plus",
      "%s de paragraphes de plus",
      "%s paragraphes de plus"
    ],
    "Always translate": "Toujours traduire",
    "As spoken": "Langue d\u2019origine",
    "Bill": "Projet de loi",
    "Enter a postal code, name, or phrase": "Entrez un code postal, un nom ou une expression",
    "From now on, statements will appear in their original language across this site.": "Dor\u00e9navant, les interventions s\u2019afficheront dans leur langue d\u2019origine partout sur le site.",
    "Loading\u2026": "Chargement\u2026",
    "Never translate": "Ne jamais traduire",
    "No results": "Aucun r\u00e9sultat",
    "One result": "Un r\u00e9sultat",
    "Oops! There was a problem logging you out.": "Oups! Un probl\u00e8me est survenu lors de votre d\u00e9connexion.",
    "Our committee data starts in 2006, so there\u2019s often a spike here.": "Nos donn\u00e9es sur les comit\u00e9s commencent en 2006, d\u2019o\u00f9 le bond qu\u2019on observe souvent ici.",
    "Partially translated": "Partiellement traduit",
    "Speech (Committee meeting)": "Intervention (r\u00e9union de comit\u00e9)",
    "Speech (House debate)": "Intervention (d\u00e9bat \u00e0 la Chambre)",
    "The rest": "La suite",
    "To copy, press Ctrl-C (Command-C on Mac), then Enter": "Pour copier, appuyez sur Ctrl-C (Commande-C sur Mac), puis sur Entr\u00e9e",
    "Translated": "Traduit",
    "Your alert has been created for %(query)s.": "Votre alerte a \u00e9t\u00e9 cr\u00e9\u00e9e pour %(query)s.",
    "abbrev. month\u0004April": "avr.",
    "abbrev. month\u0004Aug.": "ao\u00fbt",
    "abbrev. month\u0004Dec.": "d\u00e9c.",
    "abbrev. month\u0004Feb.": "f\u00e9vr.",
    "abbrev. month\u0004Jan.": "janv.",
    "abbrev. month\u0004July": "juill.",
    "abbrev. month\u0004June": "juin",
    "abbrev. month\u0004March": "mars",
    "abbrev. month\u0004May": "mai",
    "abbrev. month\u0004Nov.": "nov.",
    "abbrev. month\u0004Oct.": "oct.",
    "abbrev. month\u0004Sept.": "sept.",
    "party\u0004Bloc Qu\u00e9b\u00e9cois": "Bloc Qu\u00e9b\u00e9cois",
    "party\u0004Canadian Alliance": "Alliance canadienne",
    "party\u0004Conservative": "Conservateur",
    "party\u0004Green": "Vert",
    "party\u0004Independent": "Ind\u00e9pendant",
    "party\u0004Liberal": "Lib\u00e9ral",
    "party\u0004NDP": "NPD",
    "party\u0004Progressive Conservative": "Progressiste-conservateur",
    "party\u0004Reform": "R\u00e9formiste",
    "text": "texte"
  };
  for (const key in newcatalog) {
    django.catalog[key] = newcatalog[key];
  }
  

  if (!django.jsi18n_initialized) {
    django.gettext = function(msgid) {
      const value = django.catalog[msgid];
      if (typeof value === 'undefined') {
        return msgid;
      } else {
        return (typeof value === 'string') ? value : value[0];
      }
    };

    django.ngettext = function(singular, plural, count) {
      const value = django.catalog[singular];
      if (typeof value === 'undefined') {
        return (count == 1) ? singular : plural;
      } else {
        return value.constructor === Array ? value[django.pluralidx(count)] : value;
      }
    };

    django.gettext_noop = function(msgid) { return msgid; };

    django.pgettext = function(context, msgid) {
      let value = django.gettext(context + '\x04' + msgid);
      if (value.includes('\x04')) {
        value = msgid;
      }
      return value;
    };

    django.npgettext = function(context, singular, plural, count) {
      let value = django.ngettext(context + '\x04' + singular, context + '\x04' + plural, count);
      if (value.includes('\x04')) {
        value = django.ngettext(singular, plural, count);
      }
      return value;
    };

    django.interpolate = function(fmt, obj, named) {
      if (named) {
        return fmt.replace(/%\(\w+\)s/g, function(match){return String(obj[match.slice(2,-2)])});
      } else {
        return fmt.replace(/%s/g, function(match){return String(obj.shift())});
      }
    };


    /* formatting library */

    django.formats = {
    "DATETIME_FORMAT": "j F Y H:i",
    "DATETIME_INPUT_FORMATS": [
      "%d/%m/%Y %H:%M:%S",
      "%d/%m/%Y %H:%M:%S.%f",
      "%d/%m/%Y %H:%M",
      "%Y-%m-%d %H:%M:%S",
      "%Y-%m-%d %H:%M:%S.%f",
      "%Y-%m-%d %H:%M",
      "%Y-%m-%d"
    ],
    "DATE_FORMAT": "j F Y",
    "DATE_INPUT_FORMATS": [
      "%d/%m/%Y",
      "%d/%m/%y",
      "%Y-%m-%d"
    ],
    "DECIMAL_SEPARATOR": ",",
    "FIRST_DAY_OF_WEEK": 1,
    "MONTH_DAY_FORMAT": "j F",
    "NUMBER_GROUPING": 3,
    "SHORT_DATETIME_FORMAT": "d/m/Y H:i",
    "SHORT_DATE_FORMAT": "d/m/Y",
    "THOUSAND_SEPARATOR": "\u00a0",
    "TIME_FORMAT": "G \\h i",
    "TIME_INPUT_FORMATS": [
      "%H:%M:%S",
      "%H:%M:%S.%f",
      "%H:%M"
    ],
    "YEAR_MONTH_FORMAT": "F Y"
  };

    django.get_format = function(format_type) {
      const value = django.formats[format_type];
      if (typeof value === 'undefined') {
        return format_type;
      } else {
        return value;
      }
    };

    /* add to global namespace */
    globals.pluralidx = django.pluralidx;
    globals.gettext = django.gettext;
    globals.ngettext = django.ngettext;
    globals.gettext_noop = django.gettext_noop;
    globals.pgettext = django.pgettext;
    globals.npgettext = django.npgettext;
    globals.interpolate = django.interpolate;
    globals.get_format = django.get_format;

    django.jsi18n_initialized = true;
  }
};

