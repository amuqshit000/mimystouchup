from django import template
from django.utils.translation import gettext_lazy as _

from apps.workflow.models import Photo

register = template.Library()

REASON_LABELS = {
    "no scanner configured": _("Automatic checking is off, so every photo is reviewed by you."),
    "scanner unavailable": _("The automatic check was unavailable. Please review this photo."),
    "approved by staff": _("Approved by staff"),
    "rejected by staff": _("Rejected by staff"),
}


@register.filter
def reason_label(reason):
    """Friendly wording for system moderation reasons; staff-written reasons pass through."""
    return REASON_LABELS.get(reason, reason)


@register.simple_tag
def pending_ids(messages):
    """Message ids that still show a photo being checked; the poller refreshes them."""
    return [m.pk for m in messages
            if any(p.status == Photo.Status.PENDING for p in m.photos.all())]


@register.filter
def is_mine(message, user):
    return message.author_id is not None and message.author_id == getattr(user, "pk", None)
