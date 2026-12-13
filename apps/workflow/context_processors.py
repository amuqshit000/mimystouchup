from django.utils.functional import SimpleLazyObject

from .chat import unread_total


def chat(request):
    """`unread_messages` for the header badge, computed only if a template uses it."""
    user = getattr(request, "user", None)
    return {"unread_messages": SimpleLazyObject(
        lambda: unread_total(user) if user is not None else 0)}
