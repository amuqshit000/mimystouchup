"""Request IDs (every environment) and the client address behind the proxy (production)."""

import contextvars
import ipaddress
import logging
import re
import uuid

from django.conf import settings


class ProxyClientIPMiddleware:
    """Behind the HTTPS proxy (Caddy) every request comes from the proxy's address. This
    replaces REMOTE_ADDR with the client address the trusted proxy appended to
    X-Forwarded-For, so rate limits, sign-in protection and audit records see real visitors.

    Only the last TRUSTED_PROXY_COUNT entries are trusted: earlier entries can be forged by
    the client, the ones added by our own proxy can't.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self.count = getattr(settings, "TRUSTED_PROXY_COUNT", 1)

    def __call__(self, request):
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if self.count and forwarded:
            hops = [h.strip() for h in forwarded.split(",") if h.strip()]
            if len(hops) >= self.count:
                candidate = hops[-self.count]
                try:
                    ipaddress.ip_address(candidate)
                except ValueError:
                    pass
                else:
                    request.META["REMOTE_ADDR"] = candidate
        return self.get_response(request)


# --- request IDs ------------------------------------------------------------------------------

CURRENT_REQUEST_ID = contextvars.ContextVar("request_id", default="-")
SAFE_ID = re.compile(r"^[A-Za-z0-9-]{8,64}$")


class RequestIDMiddleware:
    """Give every request an ID: in the X-Request-ID response header, every log line, audit
    entries and the error page, so a customer's "something went wrong" can be matched to the
    server log. A valid X-Request-ID from the proxy is kept."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        incoming = request.META.get("HTTP_X_REQUEST_ID", "")
        request.request_id = incoming if SAFE_ID.match(incoming) else uuid.uuid4().hex
        token = CURRENT_REQUEST_ID.set(request.request_id)
        try:
            response = self.get_response(request)
        finally:
            CURRENT_REQUEST_ID.reset(token)
        response["X-Request-ID"] = request.request_id
        return response


class RequestIDLogFilter(logging.Filter):
    def filter(self, record):
        record.request_id = CURRENT_REQUEST_ID.get()
        return True
