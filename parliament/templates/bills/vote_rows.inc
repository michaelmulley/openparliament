{% load i18n %}<table class="vote-rows">
  <tbody>
  {% for vote in votes %}
    <tr>
      <td class="vote-number"><a href="{{ vote.get_absolute_url }}">{% if bill_page %}{{ vote.date|date:"DATE_FORMAT" }}{% else %}#{{ vote.number }}{% endif %}</a></td>
      <td class="vote-result"><span class="vote-result-{{ vote.result }}">{{ vote.get_result_display }}</span></td>
      <td class="vote-description">{% if vote.bill and not bill_page %}<a href="{{ vote.bill.get_absolute_url }}">{{ vote.bill.number }}</a> {% endif %}{{ vote.description }}</td>
      <td class="vote-parties">{% if vote.party_votes %}
        <button type="button" class="party-votes" popovertarget="party-votes-{{ vote.id }}">{% for pv in vote.party_votes %}{% blocktrans asvar party_vote_label with party=pv.party.short_name vote=pv.get_tally_display %}{{ party }}: {{ vote }}{% endblocktrans %}{% include "bills/party_vote_dot.inc" with title=party_vote_label %}{% endfor %}</button>
        <div class="party-vote-breakdown" id="party-votes-{{ vote.id }}" popover>
          <ul>{% for pv in vote.party_votes %}
            <li>{% include "bills/party_vote_dot.inc" with title="" %}<span class="party-name partytext_{{ pv.party.slug|lower }}">{{ pv.party.short_name }}</span><span class="party-vote-label{% if pv.yes_share is None %} party-vote-label-none{% endif %}">{{ pv.get_tally_display }}</span></li>{% endfor %}
          </ul>
        </div>
      {% endif %}</td>
    </tr>
  {% endfor %}
  </tbody>
</table>
