{% load static i18n %}
<img class="ai_warning_icon" src="{% static "images/robot-1.svg" %}" alt="{% trans "line drawing of robot" %}">
<p class="ai_warning_text"><span {% if hl %}class="hl"{% endif %}>{% if summary_of %}{% blocktrans %}This is a <b>computer-generated</b> summary of {{ summary_of }}.{% endblocktrans %}{% else %}{% blocktrans %}This summary is <b>computer-generated</b>.{% endblocktrans %}{% endif %}
{% trans "Usually it’s accurate, but every now and then it’ll contain inaccuracies or total fabrications." %}</span></p>