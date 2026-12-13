from django.conf import settings
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateTimeRangeField, RangeOperators
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from apps.core.translation import TranslatedModel


class ServiceCategory(models.TextChoices):
    MAKEUP = "makeup", _("Makeup")
    HENNA = "henna", _("Henna")
    HAIR = "hair", _("Hairstyling")


class PublishedQuerySet(models.QuerySet):
    def published(self):
        return self.filter(is_published=True)


class TravelArea(TranslatedModel):
    """Places Mimy travels to. Travel cost is quoted per enquiry, never fixed here."""

    name_en = models.CharField(max_length=100)
    name_bn = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "name_en"]

    def __str__(self):
        return self.name_en


class Service(TranslatedModel):
    slug = models.SlugField(max_length=80, unique=True)
    category = models.CharField(max_length=20, choices=ServiceCategory.choices)
    name_en = models.CharField(max_length=120)
    name_bn = models.CharField(max_length=120, blank=True)
    summary_en = models.CharField(max_length=240, blank=True)
    summary_bn = models.CharField(max_length=240, blank=True)
    description_en = models.TextField(blank=True)
    description_bn = models.TextField(blank=True)
    includes_en = models.TextField(blank=True, help_text="One item per line")
    includes_bn = models.TextField(blank=True, help_text="One item per line")
    starting_price_paisa = models.PositiveBigIntegerField(
        help_text="Public 'starting from' price in paisa (৳1 = 100 paisa)")
    typical_duration_minutes = models.PositiveIntegerField(default=90)
    offers_studio = models.BooleanField(default=True)
    offers_travel = models.BooleanField(default=True)
    image = models.ImageField(upload_to="services/", blank=True)
    image_alt_en = models.CharField(max_length=200, blank=True)
    image_alt_bn = models.CharField(max_length=200, blank=True)
    is_published = models.BooleanField(default=False)
    sort_order = models.PositiveSmallIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    objects = PublishedQuerySet.as_manager()

    class Meta:
        ordering = ["sort_order", "name_en"]

    def __str__(self):
        return self.name_en

    def get_absolute_url(self):
        return reverse("beauty:service_detail", args=[self.slug])

    def includes_list(self):
        return [line.strip() for line in self.t("includes").splitlines() if line.strip()]


class GalleryItem(TranslatedModel):
    category = models.CharField(max_length=20, choices=ServiceCategory.choices)
    service = models.ForeignKey(
        Service, null=True, blank=True, on_delete=models.SET_NULL, related_name="gallery_items")
    image = models.ImageField(upload_to="portfolio/")
    title_en = models.CharField(max_length=120)
    title_bn = models.CharField(max_length=120, blank=True)
    alt_en = models.CharField("image description (English)", max_length=200)
    alt_bn = models.CharField("image description (Bangla)", max_length=200, blank=True)
    # Optional "before makeup" photo of the same person and pose. When set, the portfolio shows
    # a before/after slider. Only use real photos of the same client, taken with her consent.
    before_image = models.ImageField(
        "before photo", upload_to="portfolio/before/", blank=True,
        help_text="Optional. The same client before makeup, same pose and light. Shows a "
                  "before/after slider on the Portfolio page.")
    before_alt_en = models.CharField("before photo description (English)", max_length=200,
                                     blank=True)
    before_alt_bn = models.CharField("before photo description (Bangla)", max_length=200,
                                     blank=True)
    is_published = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False)
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = PublishedQuerySet.as_manager()

    class Meta:
        ordering = ["sort_order", "-created_at"]

    def __str__(self):
        return self.title_en


class Artist(models.Model):
    """Mimy is the only artist at launch; appointments keep an artist for later delegation."""

    display_name = models.CharField(max_length=100)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="artist")
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["is_default"], condition=Q(is_default=True), name="one_default_artist"),
        ]

    def __str__(self):
        return self.display_name

    @classmethod
    def default(cls):
        return cls.objects.filter(is_default=True, is_active=True).first()


class Reservation(models.Model):
    """Appointments and calendar blocks share this table so one exclusion constraint prevents any
    overlap for an artist. Ranges are half-open [start, end): adjacent reservations may touch.
    Appointment ranges include travel buffers."""

    class Kind(models.TextChoices):
        BLOCK = "block", _("Calendar block")
        APPOINTMENT = "appointment", _("Appointment")

    artist = models.ForeignKey(Artist, on_delete=models.PROTECT, related_name="reservations")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    during = DateTimeRangeField(default_bounds="[)")
    is_active = models.BooleanField(default=True)
    private_note = models.CharField(
        max_length=200, blank=True, help_text="Staff only. Never shown on the public calendar.")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["during"]
        constraints = [
            ExclusionConstraint(
                name="reservation_no_overlap",
                expressions=[("artist", RangeOperators.EQUAL),
                             ("during", RangeOperators.OVERLAPS)],
                condition=Q(is_active=True),
            ),
            models.CheckConstraint(
                name="reservation_half_open_nonempty",
                condition=Q(during__isempty=False, during__lower_inc=True,
                            during__upper_inc=False, during__lower_inf=False,
                            during__upper_inf=False),
            ),
        ]

    def __str__(self):
        return f"{self.get_kind_display()} {self.during.lower:%Y-%m-%d %H:%M}"


class BeautyEnquiry(models.Model):
    """Typed detail of a beauty WorkRequest. Collects what Mimy needs to quote: services and
    client counts (no names per participant), date and times, studio or venue."""

    class Location(models.TextChoices):
        STUDIO = "studio", _("In the studio")
        TRAVEL = "travel", _("At my venue")

    request = models.OneToOneField("workflow.WorkRequest", on_delete=models.CASCADE,
                                   primary_key=True, related_name="beautyenquiry")
    event_date = models.DateField(_("event date"))
    preferred_start = models.TimeField(_("preferred start time"))
    ready_by = models.TimeField(_("ready by"), null=True, blank=True)
    alternate_date = models.DateField(_("alternate date"), null=True, blank=True)
    alternate_start = models.TimeField(_("alternate start time"), null=True, blank=True)
    location = models.CharField(_("location"), max_length=10, choices=Location.choices)
    travel_area = models.ForeignKey(TravelArea, null=True, blank=True, on_delete=models.PROTECT,
                                    verbose_name=_("area"))
    venue_name = models.CharField(_("venue name"), max_length=150, blank=True)
    venue_address = models.TextField(_("venue address"), max_length=500, blank=True)
    venue_notes = models.CharField(_("directions or venue notes"), max_length=300, blank=True)
    contact_phone = models.CharField(_("contact phone for the day"), max_length=30)
    notes = models.TextField(_("anything else"), max_length=2000, blank=True)
    # Mimy is the only artist at launch; kept for later delegation.
    artist = models.ForeignKey(Artist, null=True, blank=True, on_delete=models.PROTECT,
                               related_name="enquiries")

    class Meta:
        constraints = [
            models.CheckConstraint(
                name="travel_needs_area_and_address",
                condition=Q(location="studio") | (Q(travel_area__isnull=False)
                                                  & ~Q(venue_address="")),
            ),
        ]

    def __str__(self):
        return f"Enquiry {self.request.reference}"

    @property
    def total_clients(self) -> int:
        return sum(line.client_count for line in self.lines.all())

    @property
    def estimated_from_paisa(self) -> int:
        """Sum of public 'starting from' prices x clients. Not a quote."""
        return sum(line.starting_price_paisa * line.client_count for line in self.lines.all())


class ServiceRequestLine(models.Model):
    enquiry = models.ForeignKey(BeautyEnquiry, on_delete=models.CASCADE, related_name="lines")
    service = models.ForeignKey(Service, on_delete=models.PROTECT, related_name="+")
    client_count = models.PositiveSmallIntegerField()
    # Snapshot of what the customer saw when asking.
    service_name_en = models.CharField(max_length=120)
    service_name_bn = models.CharField(max_length=120, blank=True)
    starting_price_paisa = models.PositiveBigIntegerField()

    class Meta:
        ordering = ["pk"]
        constraints = [
            models.UniqueConstraint(fields=["enquiry", "service"], name="one_line_per_service"),
            models.CheckConstraint(name="client_count_1_to_50",
                                   condition=Q(client_count__gte=1, client_count__lte=50)),
        ]

    def __str__(self):
        return f"{self.service_name_en} x {self.client_count}"

    def t(self, field):
        from apps.core.translation import translated

        return translated(self, field)


class Appointment(models.Model):
    """A confirmed booking. Created only by artist confirmation of an accepted quote revision,
    together with its calendar reservation (service time plus travel buffers) and invoice, in
    one transaction. One booking per enquiry."""

    class Status(models.TextChoices):
        CONFIRMED = "confirmed", _("Confirmed")
        COMPLETED = "completed", _("Completed")
        CANCELLED = "cancelled", _("Cancelled")

    enquiry = models.OneToOneField(BeautyEnquiry, on_delete=models.PROTECT,
                                   related_name="appointment")
    quote = models.OneToOneField("billing.Quote", on_delete=models.PROTECT,
                                 related_name="appointment")
    artist = models.ForeignKey(Artist, on_delete=models.PROTECT, related_name="appointments")
    reservation = models.OneToOneField(Reservation, on_delete=models.PROTECT,
                                       related_name="appointment")
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.CONFIRMED,
                              db_index=True)
    confirmed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                     related_name="+")
    confirmed_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancel_reason = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["starts_at"]
        constraints = [
            models.CheckConstraint(name="appointment_times_in_order",
                                   condition=Q(ends_at__gt=models.F("starts_at"))),
        ]

    def __str__(self):
        return f"Appointment {self.enquiry.request.reference}"

    @property
    def request(self):
        return self.enquiry.request
