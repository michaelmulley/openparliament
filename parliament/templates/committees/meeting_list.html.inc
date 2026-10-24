{% load i18n %}<div class="row tile dense small-up-2 medium-up-4">{% for meeting in meetings %}
	<div class="column column-block{% if not meeting.evidence_id %} no_evidence{% endif %}">
		<a href="{% url "committee_meeting" committee_slug=committee.slug session_id=meeting.session_id number=meeting.number %}">{% if include_year %}{{ meeting.date|date:"DATE_FORMAT" }}{% else %}{{ meeting.date|date:"ABBR_MONTH_DAY_FORMAT" }}{% endif %}</a>
		{% if meeting.in_camera %} <i class="icon-lock tip" title="{% trans "This meeting was held in camera. That means we don't get to know what happened." %}"></i>{% endif %}
	</div>{% endfor %}
</div>
