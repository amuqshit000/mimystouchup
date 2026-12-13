from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from .translation import TranslatedModel


def _paragraphs(text: str) -> list[str]:
    text = text.replace("\r\n", "\n")
    return [" ".join(p.split()) for p in text.split("\n\n") if p.strip()]


class Business(TranslatedModel):
    """The two brands that share this application."""

    class Slug(models.TextChoices):
        TOUCHUP = "touchup", "Mimy's Touchup"
        FERRY = "ferry", "Ferry"

    slug = models.CharField(max_length=20, choices=Slug.choices, unique=True)
    name_en = models.CharField(_("name (English)"), max_length=120)
    name_bn = models.CharField(_("name (Bangla)"), max_length=120, blank=True)
    tagline_en = models.CharField(_("tagline (English)"), max_length=200, blank=True)
    tagline_bn = models.CharField(_("tagline (Bangla)"), max_length=200, blank=True)
    contact_email = models.EmailField(_("contact email"), blank=True)
    contact_phone = models.CharField(_("contact phone"), max_length=30, blank=True)
    whatsapp_number = models.CharField(
        _("WhatsApp number"), max_length=30, blank=True,
        help_text=_("International format without +, e.g. 8801XXXXXXXXX"))
    messenger_url = models.URLField(_("Messenger link"), blank=True)
    facebook_url = models.URLField(_("Facebook page"), blank=True)
    instagram_url = models.URLField(_("Instagram profile"), blank=True)
    address_en = models.CharField(_("studio address (English)"), max_length=255, blank=True)
    address_bn = models.CharField(_("studio address (Bangla)"), max_length=255, blank=True)
    maps_url = models.URLField(_("map link"), blank=True,
                               help_text=_("A Google Maps link to the studio"))
    opening_hours_en = models.CharField(_("opening hours (English)"), max_length=200,
                                        blank=True, help_text=_("e.g. Sat–Thu, 10am–8pm"))
    opening_hours_bn = models.CharField(_("opening hours (Bangla)"), max_length=200, blank=True)
    meta_description_en = models.CharField(
        _("search description (English)"), max_length=300, blank=True,
        help_text=_("Shown under the site name in Google and in link previews. "
                    "About 150 characters."))
    meta_description_bn = models.CharField(_("search description (Bangla)"), max_length=300,
                                           blank=True)
    about_en = models.TextField(
        _("about text (English)"), blank=True,
        help_text=_("For the About page. Leave a blank line between paragraphs."))
    about_bn = models.TextField(_("about text (Bangla)"), blank=True)
    portrait = models.ImageField(_("portrait"), upload_to="brand/", blank=True)
    portrait_alt_en = models.CharField(_("portrait description (English)"), max_length=200,
                                       blank=True, help_text=_("Describe the photo for people "
                                                               "who can't see it."))
    portrait_alt_bn = models.CharField(_("portrait description (Bangla)"), max_length=200,
                                       blank=True)
    logo = models.ImageField(_("logo"), upload_to="brand/", blank=True,
                             help_text=_("PNG with a transparent background works best."))
    is_active = models.BooleanField(_("active"), default=True)

    # Ferry shop settings (ignored for Mimy's Touchup).
    checkout_enabled = models.BooleanField(
        _("website checkout on"), default=False,
        help_text=_("Let customers place priced orders on the website. Turn on only once the "
                    "return, exchange and cancellation policy below is final."))
    cod_advance_percent = models.PositiveSmallIntegerField(
        _("cash on delivery advance (%)"), default=30,
        validators=[MinValueValidator(25), MaxValueValidator(50)],
        help_text=_("Paid upfront on the item price, plus the delivery fee. Between 25 and 50."))
    policies_en = models.TextField(
        _("return, exchange and cancellation policy (English)"), blank=True,
        help_text=_("Shown at checkout and on the policy page. Leave a blank line between "
                    "paragraphs."))
    policies_bn = models.TextField(_("return, exchange and cancellation policy (Bangla)"),
                                   blank=True)
    ai_replies_enabled = models.BooleanField(
        _("automatic chat replies on"), default=False,
        help_text=_("The local assistant answers simple questions and hands everything else to "
                    "Mimy. Can be switched on only after a passing evaluation (Dashboard → "
                    "Assistant)."))

    class Meta:
        verbose_name = _("business")
        verbose_name_plural = _("businesses")
        ordering = ["slug"]

    def __str__(self):
        return self.name_en

    @property
    def whatsapp_url(self) -> str:
        return f"https://wa.me/{self.whatsapp_number}" if self.whatsapp_number else ""

    def about_paragraphs(self) -> list[str]:
        return _paragraphs(self.t("about"))

    def policy_paragraphs(self) -> list[str]:
        return _paragraphs(self.t("policies"))

    @classmethod
    def touchup(cls):
        return cls.objects.filter(slug=cls.Slug.TOUCHUP).first()

    @classmethod
    def ferry(cls):
        return cls.objects.filter(slug=cls.Slug.FERRY).first()
