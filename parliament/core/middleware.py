from django.utils.cache import patch_vary_headers


def sentry_js_country_middleware(get_response):
    """Decides whether pages load Sentry's browser JS: only for visitors in
    Canada. Non-Canadian visitors include a lot of bots that generate spurious
    errors.

    The full-page cache is shared between visitors, so this reduces the header
    to CA/other and varies the cache on it: at most one cached copy per group.
    It must sit between UpdateCacheMiddleware and FetchFromCacheMiddleware.
    """
    def middleware(request):
        country = request.META.get('HTTP_CF_IPCOUNTRY')
        if country and country != 'CA':
            request.META['HTTP_CF_IPCOUNTRY'] = 'other'
        request.load_sentry_js = request.META.get('HTTP_CF_IPCOUNTRY', 'CA') == 'CA'
        response = get_response(request)
        patch_vary_headers(response, ('CF-IPCountry',))
        return response
    return middleware
