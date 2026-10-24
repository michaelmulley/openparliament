(function () {

    var accache = {};

    if (!OP.search) { OP.search = {};}

    OP.search.VSfacetMatches = function(callback) {
        callback([
            'MP', 'Party', 'Committee', 'Province', 'Type'
        ]);
    };

    OP.search.VSvalueMatches = function(facet, searchTerm, callback) {
        switch (facet) {
            case 'Year':
                callback([
                    '1994','1995','1996','1997','1998','1999','2000','2001',
                    '2002','2003','2004','2005','2006','2007','2008','2009',
                    '2010','2011','2012'
                ], {preserveOrder: true});
                break;
            case 'MP':
//            case 'Person':
                $.getJSON('/politicians/autocomplete/?' + $.param({q: searchTerm}), function (data) {
                    callback(data.content);
                });
                break;
            case 'Party':
                callback([
                    {value: 'Conservative', label: pgettext('party', 'Conservative')},
                    {value: 'Liberal', label: pgettext('party', 'Liberal')},
                    {value: 'NDP', label: pgettext('party', 'NDP')},
                    {value: 'Bloc', label: pgettext('party', 'Bloc Québécois')},
                    {value: 'Green', label: pgettext('party', 'Green')},
                    {value: 'Progressive Conservative', label: pgettext('party', 'Progressive Conservative')},
                    {value: 'Reform', label: pgettext('party', 'Reform')},
                    {value: 'Canadian Alliance', label: pgettext('party', 'Canadian Alliance')},
                    {value: 'Independent', label: pgettext('party', 'Independent')}
                ], {preserveOrder: true});
                break;
            case 'Province':
                callback([
                    'AB',
                    'BC',
                    'MB',
                    'NB',
                    'NL',
                    'NS',
                    'NT',
                    'NU',
                    'ON',
                    'PE',
                    'QC',
                    'SK',
                    'YK'
                ], {preserveOrder: true});
                break;
            case 'Committee':
                if (accache.committees) {
                    return callback(accache.committees, {preserveOrder: true});
                }
                $.getJSON('/committees/?format=json&limit=100', function(data) {
                    accache.committees = _.map(data.objects, function(i) { 
                        return {
                            value: i.slug,
                            label: i.name[OP.LANG]
                        };
                    });
                    callback(accache.committees, {preserveOrder: true});
                });
                break;
            case 'Type':
                callback([
                    {label: gettext('Speech (House debate)'), value: 'debate'},
                    {label: gettext('Speech (Committee meeting)'), value: 'committee'},
                    {label: gettext('Bill'), value: 'bill'}
                ]);
                break;
        }
    };

})();