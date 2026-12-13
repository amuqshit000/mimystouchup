"""Writing and moderating reviews. Only the customer of a completed booking or order can review
it, once (they can edit it later; an edit goes back to Mimy before it is shown again)."""

from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from apps.audit.models import AuditEvent
from apps.notifications.outbox import queue_email, staff_recipients
from apps.workflow.models import RequestStatus, WorkRequest

from .models import Review


class ReviewError(Exception):
    pass


def can_review(work_request: WorkRequest, user) -> bool:
    return (user.is_authenticated and work_request.customer_id == user.pk
            and work_request.status == RequestStatus.COMPLETED)


def public_name(user) -> str:
    """"Nusrat Jahan" -> "Nusrat J."; nothing if the customer gave no name (the page then says
    "Customer")."""
    parts = (user.full_name or "").split()
    if not parts:
        return ""
    if len(parts) == 1:
        return parts[0][:60]
    return f"{parts[0]} {parts[-1][0]}."[:60]


def submit_review(*, reference: str, user, rating: int, body: str, language: str,
                  http_request=None) -> Review:
    """Create the customer's review, or update it (back to waiting for approval)."""
    body = body.strip()
    if not 1 <= int(rating) <= 5:
        raise ReviewError("rating out of range")
    with transaction.atomic():
        work_request = (WorkRequest.objects.select_for_update().select_related("business")
                        .filter(reference=reference, customer=user).first())
        if work_request is None or not can_review(work_request, user):
            raise ReviewError("not eligible")
        review = Review.objects.select_for_update().filter(request=work_request).first()
        if review is None:
            review = Review.objects.create(
                business=work_request.business, request=work_request, customer=user,
                rating=rating, body=body, language=language, display_name=public_name(user))
            action, before = "review.submitted", {}
        else:
            if (review.rating, review.body) == (rating, body):
                return review  # nothing changed (double submit)
            before = {"rating": review.rating, "body": review.body, "status": review.status}
            review.rating, review.body, review.language = rating, body, language
            review.display_name = public_name(user)
            review.status = Review.Status.PENDING
            review.revision += 1
            review.save()
            action = "review.edited"
        for staff in staff_recipients():
            queue_email(f"review:{review.pk}:{review.revision}", staff, "staff_request_update", {
                "reference": work_request.reference, "event": "review",
                "customer_name": user.get_full_name(), "rating": rating,
                "action_url": reverse("dashboard:reviews") + "?show=pending"})
        AuditEvent.record(http_request, action, review, before=before,
                          after={"rating": rating, "status": review.status})
    return review


def moderate(*, review_id: int, staff, publish: bool, reply: str = "", note: str = "",
             http_request=None) -> Review:
    with transaction.atomic():
        review = Review.objects.select_for_update().get(pk=review_id)
        before = {"status": review.status, "reply": review.reply}
        review.status = Review.Status.PUBLISHED if publish else Review.Status.REJECTED
        review.reply = reply.strip()
        review.staff_note = note.strip()[:300]
        review.moderated_at = timezone.now()
        review.moderated_by = staff
        if publish and review.published_at is None:
            review.published_at = review.moderated_at
        review.save()
        AuditEvent.record(http_request, "review.moderated", review, before=before,
                          after={"status": review.status, "reply": review.reply})
    return review


def published_for(slug: str, limit: int = 6) -> dict:
    """Reviews for a brand's public page: the latest few and the overall rating."""
    reviews = Review.objects.published().for_brand(slug)
    return {"reviews": list(reviews[:limit]), "summary": reviews.summary()}
