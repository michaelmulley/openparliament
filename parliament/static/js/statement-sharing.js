(function () {
  
  var $element,
    $anchor,
    $statement;

  $('body').on('click', '.statement .sharing-tools', function(e) {
    e.preventDefault();
    $element = $('#sharing-tools-dropdown');

    if ($element.hasClass('is-open')) {
      _closeDropdown();
      if ($anchor[0] === e.target) {
        // If the user clicked the same link used to originally open,
        // toggle off. Otherwise, reposition and reopen.
        return;
      }
    }
    $anchor = $(e.target);
    $statement = $anchor.closest('.statement');
    _setDropdownPosition();
    _setDropdownContent();
    $element.addClass('is-open');
    _addDropdownBodyHandler();
  });

  $(document).on('keydown', function(e) {
    if (e.key === 'Escape' && $element && $element.hasClass('is-open')) {
      _closeDropdown();
      $anchor.focus();
    }
  });

  var _setDropdownPosition = function() {
    $element
      .css({'width': '', 'height': 'auto'})
      .offset(Foundation.Box.GetOffsets($element, $anchor, 'right bottom', 6, 0));

    if (!Foundation.Box.ImNotTouchingYou($element, null, true)) {
      var margin = 8;
      $element.css({'width': Foundation.Box.GetDimensions($element).windowDims.width - 2 * margin});
      var offset = Foundation.Box.GetOffsets($element, $anchor, 'center bottom', 6, 0, true);
      offset.left = $(window).scrollLeft() + margin;
      $element.offset(offset);
    }
  };

  var _addDropdownBodyHandler = function() {
    $(document.body)
      .off('click.statement-sharing-dropdown')
      .on('click.statement-sharing-dropdown', function(e) {
        if ($element.is(e.target) || $element.find(e.target).length)
          return;
        if ($anchor.is(e.target) || $anchor.find(e.target).length)
          return;
        _closeDropdown();
        $(document.body).off('click.statement-sharing-dropdown');
      });
  };

  var _closeDropdown = function () {
      $element.removeClass('is-open').removeClass('copy-success');
  };

  var _setDropdownContent = function() {
    if (!$element.data('events-added'))
      _addDropdownEvents();
      $element.data('events-added', true);

    // Share textbox URL
    $element.find('input.statement-url').val(OP.BASE_URL + $statement.attr('data-url'));

    var statementid = $statement.attr('data-hocid');
    if (statementid && /^\d+$/.test(statementid)) {
      // Only statement IDs that are just digits are actually original, so only use those
      var parldocurl = $('a[data-hoc-doc-url]').attr('href');    
      if (parldocurl) {
        var parlstateurl = parldocurl + '#Int-' + statementid;
      }
      else {
        var parlstateurl = $statement.attr('data-url') + 'parl-redirect/';
      }
      $element.find('.parl-links').show().find('.transcript').attr('href', parlstateurl);
      $element.find('.parl-links .video').attr('href', 
        'https://www.ourcommons.ca/embed/' + OP.LANG.toLowerCase() + '/i/' + statementid + '?ml='
        + OP.LANG.toLowerCase() + '&vt=watch');
    }
    else {
      $element.find('.parl-links').hide();
    }
  }

  var _addDropdownEvents = function() {
    var _statementDescription = function() {
      var name = $.trim($statement.find('.pol_name').text());
      var topic = $.trim($statement.closest('.topic-group').find('.topic-title').first().text()
        || $statement.find('.statement_topic').text());
      if (name && topic) {
        return interpolate(gettext('%(name)s on %(topic)s'), {name: name, topic: topic}, true);
      }
      return name || topic;
    };

    $element.on('click', '.twitter', function(e) {
      e.preventDefault();
      OP.utils.openShareWindow('https://twitter.com/share?'
        + $.param({'url': $element.find('.statement-url').val(),
        'via': 'openparlca',
        'related': 'openparlca:openparliament.ca',
        'text': _statementDescription()
      }));
    })
    .on('click', '.facebook', function(e) {
      e.preventDefault();
      OP.utils.openShareWindow('https://facebook.com/sharer.php?'
        + $.param({'u': $element.find('.statement-url').val(),
        't': _statementDescription()}));
    })
    .on('click', '.bluesky', function(e) {
      e.preventDefault();
      var description = _statementDescription();
      OP.utils.openShareWindow('https://bsky.app/intent/compose?'
        + $.param({'text': (description ? description + ' ' : '') + $element.find('.statement-url').val()}));
    })
    .on('click', '.statement-url-group', function(e) {
      e.preventDefault();
      var url = $element.find('.statement-url').select().val();
      var manual_copy = function() {
        window.prompt(gettext("To copy, press Ctrl-C (Command-C on Mac), then Enter"), url);
      };
      if (!navigator.clipboard) {
        manual_copy();
        return;
      }
      navigator.clipboard.writeText(url).then(function() {
        $element.addClass('copy-success');
      }, manual_copy);
    });
  };

}());