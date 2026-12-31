{% load i18n %}{# The iframe is lazy so that nothing loads from Parliament until this is opened. #}
<details class="video-embed">
	<summary>{% if audio %}{% trans "Play the recording" %}{% else %}{% trans "Watch the video" %}{% endif %}</summary>
	<iframe src="{{ url }}" title="{% trans "Player from Parliament’s site" %}" loading="lazy" allow="autoplay; fullscreen" allowfullscreen></iframe>
</details>
