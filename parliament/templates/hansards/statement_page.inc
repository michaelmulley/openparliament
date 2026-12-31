{% load pagination i18n %}
{% if highlight_statement or highlight_statement == 0 %}
	<script type="text/javascript">
		$(function () {
			if (!window.location.hash) {
				setTimeout(
					function() { $('html, body').animate({scrollTop:$('#hl').offset().top - ($('#hl').prevAll('.transcript-topic').first().outerHeight() || 0) - 15}); },
					5
				);
			}
		});
	</script>
{% endif %}
{% foundation_paginator as pagination %}
{{ pagination }}
{% for statement in page.object_list %}{% with statement.name_info as name_info %}
	{% if forloop.first %}<section class="topic-group">{% endif %}
	{% if statement.h2 %}{% ifchanged statement.h1 statement.h2 statement.h3 statement.bill_debated_id %}
		{% if not forloop.first %}</section><section class="topic-group">{% endif %}
		<div class="row transcript-topic"><div class="columns small-12">
			<h2><span class="topic-title">{% if statement.h3 %}{{ statement.h3 }}{% else %}{{ statement.h2 }}{% endif %}</span>
			<span class="topic-context">{% if document and not bill and statement.bill_debated %}<a href="{% url "bill" session_id=document.session.id bill_number=statement.bill_debated.number %}">{% blocktrans with number=statement.bill_debated.number %}Bill {{ number }}{% endblocktrans %}</a>{% if statement.h3 or statement.h1 %}<span class="sep"> · </span>{% endif %}{% endif %}{% if statement.h3 %}{{ statement.h2 }}{% if statement.h1 %}<span class="sep"> · </span>{% endif %}{% endif %}{{ statement.h1 }}</span></h2>
		</div></div>
	{% endifchanged %}{% endif %}
	{% with statement.get_absolute_url as statementurl %}
		<div class="row statement_browser statement transcript{% if forloop.first %} first{% endif %}{% if highlight_statement == statement %} highlighted{% endif %}"
			 {% if highlight_statement == statement %}id="hl"{% else %}id="s{{ statement.slug }}"{% endif %}
			 data-url="{{ statementurl }}" data-floor="{{ statement.content_floor_if_necessary }}" {% if statement.source_id and statement.source_id.isdigit %}data-hocid="{{ statement.source_id }}"{% endif %}{% if statement.document.video_embed_url %} data-has-video{% endif %}>
			<div class="text-col{% if not statement.member.politician.headshot_thumbnail %} nophoto{% endif %}{% if not statement.who %} nospeaker{% endif %}">
				{% if statement.member.politician.headshot_thumbnail %}
					<a class="headshot" href="{{ statement.member.politician.get_absolute_url }}" tabindex="-1" aria-hidden="true"><img src="{{ statement.member.politician.headshot_thumbnail.url }}" class="headshot_thumb" alt=""></a>
				{% endif %}
				{% if statement.who %}<p class="speaking">
					{% if name_info.url %}<a href="{{ name_info.url }}">{% endif %}<span class="pol_name">{{ name_info.display_name }}</span>{% if name_info.url %}</a>{% endif %}
					{% if statement.member or name_info.post or name_info.post_reminder %}<span class="pol_affil">{% if statement.member and not name_info.speaker %}<span class="pol_party partytext_{{ statement.member.party.slug|lower }}">{{ statement.member.party.short_name }}</span><span class="sep"> · </span>{% endif %}{% if name_info.post %}{{ name_info.post }}{% if statement.member %}<span class="sep"> · </span>{{ statement.member.riding.dashed_name }}, {{ statement.member.riding.province }}{% endif %}{% elif name_info.post_reminder %}{{ name_info.post_reminder }}{% elif not name_info.named %}{{ statement.member.politician.name }}{% else %}{{ statement.member.riding.dashed_name }}, {{ statement.member.riding.province }}{% endif %}</span>{% endif %}
				</p>{% endif %}
				<div class="text">{{ statement.text_html }}</div>
			</div>

			<div class="r-ctx-col">
				<p class="statement-time"><a class="statement_time_permalink" href="{{ statementurl }}only/">{% if statements_full_date or highlight_statement == statement %}{{ statement.time|date:"LONG_DATE_FORMAT" }}<br>{{ statement.time|time:"TIME_FORMAT" }}{% else %}{% if hansard %}{% if hansard.date.day != statement.time.day %}{{ statement.time|date:"LONG_MONTH_DAY_FORMAT" }}, {% endif %}{% endif %}{{ statement.time|time:"TIME_FORMAT"|capfirst }}{% endif %}</a>{% if statements_context_link %}<br><a href="{{ statementurl }}">{% trans "See context" %}</a>{% endif %}</p>
				<div class="sharing-tools"><span>{% trans "Links & Sharing" %}</span></div>
				<div class="lang-control"><span></span></div>
				<div class="lang-preference-switch" style="display:none"><span></span></div>
			</div>
		</div>
	{% endwith %}
	{% if forloop.last %}</section>{% endif %}
{% endwith %}{% endfor %}
{{ pagination }}
{% include "hansards/sharing_tools.inc" %}
