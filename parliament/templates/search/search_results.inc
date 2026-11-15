{% load json pagination i18n humanize %}
{% if page %}
<div class="row search_header" data-years="{{ chart_years|join:"," }}" data-values="{{ chart_values|join:"," }}" data-sort="{{ sort }}" data-discontinuity="{{ discontinuity }}">
		<div class="columns small-12 medium-4 result_summary">{% if page.paginator.count == 0%}<h2>{% trans "No results found" %}</h2>{% elif page.paginator.count == 1 %}{# The lone result #}{% else %}{% blocktrans with start=page.start_index end=page.end_index count=page.paginator.count|intcomma %}Results <strong>{{ start }}</strong>-<strong>{{ end }}</strong> of <strong>{{ count }}</strong>{% endblocktrans %}{% endif %}</div>
		{% if page.paginator.count > 5 %}
			<div class="columns small-12 medium-8 sort_options">{% if 'date' in sort %}<a href="?q={{ query|urlencode }}" data-sort="">{% trans "Sort by relevance" %}</a>{% else %}{% trans "Sorted by relevance" %}{% endif %} | {% if 'date' in sort %}{% trans "Sorted by date:" %}{% else %}{% trans "Sort by date:" %}{% endif %} {% if 'desc' in sort %}{% trans "newest first" %}{% else %}<a href="?q={{ query|urlencode }}&amp;sort=date+desc" data-sort="date desc">{% trans "newest first" %}</a>{% endif %} / {% if 'asc' in sort %}{% trans "oldest first" %}{% else %}<a href="?q={{ query|urlencode }}&amp;sort=date+asc" data-sort="date asc">{% trans "oldest first" %}</a>{% endif %}</div>
		{% endif %}
</div>
{% if suggestion %}
<div class="row search_suggestion">
	<div class="columns small-12">{% with suggestion_url=suggestion|urlencode %}<p>{% blocktrans %}Did you mean <a href="?q={{ suggestion_url }}"><strong>{{ suggestion }}</strong></a>?{% endblocktrans %}</p>{% endwith %}</div>
</div>
{% endif %}
{% for result in page.object_list %}
<div class="row result" data-url="{{ result.url }}">

{% if result.django_ct == 'core.politician' %}
    <div class="search-main-col">
    	<p class="result-title"><a href="{{ result.url }}" class="pol_name">{{ result.politician }}</a></p>
    	<p>{{ result.text }}</p>
    </div>
    {#		<div class="search-context-col"><p><strong>Politician</strong></p></div>#}
{% endif %}

{% if result.django_ct == 'hansards.statement' %}
    <div class="search-main-col">
    	<p class="result-title"><a href="{{ result.url }}#hl" class="statement_topic">{% if result.topic %}{{ result.topic }}{% elif result.committee %}{% blocktrans with committee=result.committee %}{{ committee }} committee{% endblocktrans %}{% else %}{% trans "House debate" %}{% endif %}</a></p>
    	<p>{{ result.text }}</p>
    </div>
    <div class="search-context-col">
		<p>{{ result.date|date:"LONG_DATE_FORMAT"}}<span class="br slash"></span>{% if result.committee %}{% trans "Committee meeting" %}{% else %}{% trans "House debate" %}{% endif %}</p>
		<p>{% if result.politician_id %}<a href="/politicians/{{ result.politician_id }}/" class="pol_name">{{ result.politician }}</a>{% else %}<strong>{{ result.politician }}</strong>{% endif %}{% if result.party %}<span class="br space"></span><span class="tag partytag_{{ result.party|slugify }}">{{ result.party_label }}</span>{% endif %}</p>
	</div>    
{% endif %}

{% if result.django_ct == 'bills.bill' %}
	<div class="search-main-col">
		<p class="result-title"><a href="{{ result.url }}">{% blocktrans with number=result.number %}Bill {{ number }}{% endblocktrans %}</a> <span class="pol_affil">{{ result.title }}</span></p>
		<p>{{ result.text }}</p>
	</div>
	<div class="search-context-col">
		<p>{{ result.date|date:"LONG_DATE_FORMAT"}}<span class="br slash"></span>{% trans "Bill" %}</p>
		<p>{% if result.politician_id %}<a href="/politicians/{{ result.politician_id }}/" class="pol_name">{{ result.politician }}</a>{% if result.party %}<span class="br space"></span><span class="tag partytag_{{ result.party|slugify }}">{{ result.party_label }}</span>{% endif %}{% endif %}</p>
	</div>
{% endif %}

</div>
{% endfor %}

{% foundation_paginator as pagination %}{{ pagination }}

{% else %}
<div class="search-start">
	<p>{% trans "Everything said in the House of Commons since 1994 and in committees since 2006, plus bills and MPs." %}</p>
	<h2>{% trans "Ways to search" %}</h2>
	<ul class="search-examples">
		{% trans '"national housing strategy"' context "search example" as phrase_example %}
		<li><a href="?q={{ phrase_example|urlencode }}">{{ phrase_example }}</a><span>{% trans "Quotation marks find an exact word or phrase." %}</span></li>
		{% trans "pharmacare -dental" context "search example" as exclude_example %}
		<li><a href="?q={{ exclude_example|urlencode }}">{{ exclude_example }}</a><span>{% trans "A minus sign leaves out results with that word." %}</span></li>
		{% trans "rail OR transit" context "search example" as or_example %}
		<li><a href="?q={{ or_example|urlencode }}">{{ or_example }}</a><span>{% trans "OR finds results with either word." %}</span></li>
		<li><a href="?q=K1A+0A6">K1A 0A6</a><span>{% trans "A postal code takes you to the local MP." %}</span></li>
	</ul>
</div>
{% endif %}{# endif page #}
<script type="text/javascript">
	$(document).one('contentLoad', function() {
		var partyLabels = {{ party_labels|json }};
		var provinceLabels = {{ province_labels|json }};
		var doctypeLabels = {
			debate: "{{ _("House debate")|escapejs }}",
			committee: "{{ _("Committee meeting")|escapejs }}",
			mp: "{{ _("Person")|escapejs }}",
			bill: "{{ _("Bill")|escapejs }}"
		};
		var facetData = [
			{
				filterName: 'Party',
				heading: "{{ _("Party")|escapejs }}",
				moreLabel: "{{ _("more parties")|escapejs }}",
				rawValues: {{ facet_fields.party|json }},
				labelFunc: function(v) { return partyLabels[v]; }
			},
			{
				filterName: 'Province',
				heading: "{{ _("Province")|escapejs }}",
				moreLabel: "{{ _("more provinces")|escapejs }}",
				rawValues: {{ facet_fields.province|json }},
				labelFunc: function(v) { return provinceLabels[v]; }
			},
			{
				filterName: 'Person',
				heading: "{{ _("People")|escapejs }}",
				moreLabel: "{{ _("more people")|escapejs }}",
				rawValues: {{ facet_fields.politician|json }}
			},
			{
				filterName: 'Type',
				heading: "{{ _("Result type")|escapejs }}",
				moreLabel: "{{ _("more result types")|escapejs }}",
				rawValues: {{ facet_fields.doctype|json }},
				labelFunc: function(v) { return doctypeLabels[v]; }
			}
		];
		$(document).trigger('op_search_results_loaded', {
			facets: facetData,
			resultCount: {{ page.paginator.count|json }}
		});
	});
</script>
