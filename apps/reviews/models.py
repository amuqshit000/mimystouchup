"""Customer reviews. A customer can review a booking or order once it is completed; Mimy reads
every review before it is published (and again after the customer edits it)."""

from django.conf import settings
from django.db import models
from django.db.models import Avg, Count, Q
from django.utils.translation import gettext_lazy as _


class ReviewQuerySet(models.QuerySet):
    def published(self):
        return self.filter(status=Review.Status.PUBLISHED)

    def for_brand(self, slug: str):
        return self.filter(business__slug=slug)

    def summary(self) -> dict:
        """{"count": n, "average": 4.7 or None, "stars": 5} over this queryset."""
        data = self.aggregate(count=Count("pk"), average=Avg("rating"))
        average = data["average"]
        return {"count": data["count"], "average": round(average, 1) if average else None,
                "stars": round(average) if average else 0}


class Review(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", _("Waiting for approval")
        PUBLISHED = "published", _("Published")
        REJECTED = "rejected", _("Not published")

    business = models.ForeignKey("core.Business", on_delete=models.PROTECT,
                                 related_name="reviews")
    request = models.OneToOneField("workflow.WorkRequest", on_delete=models.PROTECT,
                                   related_name="review")
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                 related_name="reviews")
    rating = models.PositiveSmallIntegerField()
    body = models.TextField(max_length=1000)
    # The language the customer wrote in (the page language when they submitted).
    language = models.CharField(max_length=5, default="en")
    # Shown publicly instead of the full name, e.g. "Nusrat J."
    display_name = models.CharField(max_length=60)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING,
                              db_index=True)
    # Mimy's public reply, shown under the review.
    reply = models.TextField(max_length=600, blank=True)
    # Private: why it wasn't published (staff only).
    staff_note = models.CharField(max_length=300, blank=True)
    # Counts customer submissions, so each edit notifies Mimy once.
    revision = models.PositiveSmallIntegerField(default=1)
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    moderated_at = models.DateTimeField(null=True, blank=True)
    moderated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                     on_delete=models.SET_NULL, related_name="+")
    published_at = models.DateTimeField(null=True, blank=True)

    objects = ReviewQuerySet.as_manager()

    class Meta:
        ordering = ["-published_at", "-submitted_at"]
        constraints = [
            models.CheckConstraint(name="review_rating_1_to_5",
                                   condition=Q(rating__gte=1, rating__lte=5)),
        ]

    def __str__(self):
        return f"{self.request.reference} {self.rating}/5"

    @property
    def stars(self) -> range:
        return range(self.rating)

    @property
    def empty_stars(self) -> range:
        return range(5 - self.rating)
