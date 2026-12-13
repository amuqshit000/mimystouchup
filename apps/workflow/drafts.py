"""Drafts kept in the visitor's session so a guest can fill in an enquiry (or, later, a cart),
sign in or create an account, and come back to exactly what they entered.

Django keeps session data across login (it only rotates the session key), so the draft
survives sign-in and sign-up. Language changes don't touch the session either. Files can't be
kept in a session, so photos are attached after sign-in.
"""

import json

from django.core.serializers.json import DjangoJSONEncoder
from django.utils import timezone

SESSION_KEY = "workflow_drafts"
MAX_DRAFT_BYTES = 20_000
MAX_AGE_SECONDS = 7 * 24 * 3600


def save_draft(request, name: str, data: dict) -> None:
    payload = json.loads(json.dumps(data, cls=DjangoJSONEncoder))
    if len(json.dumps(payload)) > MAX_DRAFT_BYTES:
        return
    drafts = dict(request.session.get(SESSION_KEY, {}))
    drafts[name] = {"saved_at": timezone.now().timestamp(), "data": payload}
    request.session[SESSION_KEY] = drafts


def load_draft(request, name: str) -> dict | None:
    entry = request.session.get(SESSION_KEY, {}).get(name)
    if not entry:
        return None
    if timezone.now().timestamp() - entry.get("saved_at", 0) > MAX_AGE_SECONDS:
        clear_draft(request, name)
        return None
    return entry.get("data")


def clear_draft(request, name: str) -> None:
    drafts = dict(request.session.get(SESSION_KEY, {}))
    if drafts.pop(name, None) is not None:
        request.session[SESSION_KEY] = drafts


def querydict_to_draft(querydict, exclude=("csrfmiddlewaretoken",)) -> dict:
    """Keep multi-value fields as lists so checkbox groups round-trip."""
    return {k: querydict.getlist(k) for k in querydict if k not in exclude}


def draft_to_initial(draft: dict) -> dict:
    """Single values back to scalars; multi-value fields stay lists."""
    return {k: (v[0] if isinstance(v, list) and len(v) == 1 else v) for k, v in draft.items()}
