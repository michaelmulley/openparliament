{% load i18n %}<div class="dropdown-pane" id="sharing-tools-dropdown">
	<div class="input-group statement-url-group">
		<input type="text" class="input-group-field statement-url" readonly="true">
		<div class="input-group-button">
			<button type="button" class="button copy-statement-url"><span class="copy-initial">{% trans "Copy" %}</span><span class="copy-success">{% trans "Copied" %}</span></button>
		</div>
	</div>
	<p>{% blocktrans %}Share on <a class="twitter">Twitter</a> or <a class="facebook">Facebook</a>{% endblocktrans %}</p>
	<p class="parl-links">{% blocktrans %}Go to Parliament’s site: <a class="transcript" target="_blank">transcript</a> or <a class="video" target="_blank">video</a>.{% endblocktrans %}</p>
</div>