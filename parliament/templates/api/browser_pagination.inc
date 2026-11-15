{% if pagination.previous_url or pagination.next_url %}<nav class="api-pagination" aria-label="Pages"><ul class="pagination">
	{% if pagination.previous_url %}<li class="pagination-previous"><a href="{{ pagination.previous_url }}">Previous</a></li>{% else %}<li class="pagination-previous disabled">Previous</li>{% endif %}
	{% if pagination.next_url %}<li class="pagination-next"><a href="{{ pagination.next_url }}">Next</a></li>{% else %}<li class="pagination-next disabled">Next</li>{% endif %}
</ul></nav>{% endif %}
