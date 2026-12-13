from django.conf import settings
from django.http import Http404, HttpResponseRedirect
from django.urls import translate_url
from django.utils.http import url_has_allowed_host_and_scheme


def switch_language(request, code):
    """Language switch that works on every page, including the unprefixed staff dashboard.
    Prefixed pages (/en/..., /bn/...) are translated to the other prefix; other pages keep their
    URL and the choice is remembered in the language cookie."""
    if code not in dict(settings.LANGUAGES):
        raise Http404
    next_url = request.GET.get("next") or "/"
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()},
                                           require_https=request.is_secure()):
        next_url = "/"
    response = HttpResponseRedirect(translate_url(next_url, code))
    response.set_cookie(settings.LANGUAGE_COOKIE_NAME, code, max_age=365 * 24 * 3600,
                        samesite=settings.LANGUAGE_COOKIE_SAMESITE,
                        secure=getattr(settings, "LANGUAGE_COOKIE_SECURE", False))
    return response
