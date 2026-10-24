{% load i18n %}<div class="summary_poll"><span {% if hl %}class="hl"{% endif %}>{% trans "Was this summary helpful and accurate?" %}</span><br>
    <button class="button hollow small" onclick="OP.summary_poll_vote(3, '{{summary.id}}', '{{ summary|escapejs }}')">{% trans "Yes" %}</button>
    <button class="button hollow small" onclick="OP.summary_poll_vote(2, '{{summary.id}}', '{{ summary|escapejs }}')">{% trans "Sort of" %}</button>
    <button class="button hollow small" onclick="OP.summary_poll_vote(1, '{{summary.id}}', '{{ summary|escapejs }}')">{% trans "No" %}</button></div>

<script type="text/javascript">
OP.summary_poll_vote = function(vote, summaryId, description) {
    const pollDiv = document.querySelector('.summary_poll');
    fetch('/summaries/poll/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: 'vote=' + encodeURIComponent(vote) + '&summary_id=' + encodeURIComponent(summaryId)
    })

    .then(response => {
        if (!response.ok) {
            throw new Error('Network response was not ok for poll vote');
        }
        var message = "{{ _("Thanks for your feedback!")|escapejs }}";
        if (vote < 3) {
            var mailto = 'mailto:michael@openparliament.ca?subject=' + encodeURIComponent('Summary feedback: ' + description + " " + summaryId);
            message += " {{ _("I’d appreciate an <a href='%(mailto)s'>email</a> to point out what you didn’t like, or write below:")|escapejs }}".replace('%(mailto)s', mailto);
            pollDiv.innerHTML = `
                <span>${message}</span><br>
                <textarea id="summary_feedback_text" rows="3" style="width: 100%; max-width: 600px; display: inline-block; margin: 5px 0;" placeholder="{{ _("What was inaccurate or unhelpful?")|escapejs }}"></textarea><br>
                <button id="submit_summary_feedback" class="button hollow" style="margin: 0">{{ _("Send")|escapejs }}</button>
            `;

            document.getElementById('submit_summary_feedback').addEventListener('click', function() {
                const feedbackText = document.getElementById('summary_feedback_text').value;
                if (feedbackText.trim() === '') {
                    alert("{{ _("Please enter your feedback.")|escapejs }}");
                    return;
                }

                // Send the feedback
                fetch('/summaries/feedback/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/x-www-form-urlencoded',
                    },
                    body: 'summary_id=' + encodeURIComponent(summaryId) + '&feedback=' + encodeURIComponent(feedbackText)
                        + '&vote=' + encodeURIComponent(vote) + '&description=' + encodeURIComponent(description)
                })
                .then(feedbackResponse => {
                    if (!feedbackResponse.ok) {
                        throw new Error('Network response was not ok for feedback submission');
                    }
                    pollDiv.innerHTML = '<span>{{ _("Thank you for sending your feedback!")|escapejs }}</span>';
                })
                .catch(error => {
                    pollDiv.innerHTML = '<span>{{ _("Sorry, there was an error submitting your feedback. Please try again later.")|escapejs }}</span>';
                    throw error;
                });
            });
        } else {
            // Just show thank you message for 'Yes' vote
            pollDiv.innerHTML = '<span>' + message + '</span>';
        }
    })
    .catch(error => {
        pollDiv.innerHTML = '<span>{{ _("Sorry, there was an error recording your vote. Please try again later.")|escapejs }}</span>';
        throw error;
    });
}
</script>