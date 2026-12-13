import io

import pytest
from allauth.account.models import EmailAddress
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image

from apps.accounts.models import Role, User
from apps.beauty.models import Artist, GalleryItem, Service, TravelArea
from apps.core.models import Business
from apps.ferry.models import OptionGroup, OptionValue, Product

PASSWORD = "test-password-123"


def make_user(email, role=Role.CUSTOMER):
    user = User.objects.create_user(email=email, password=PASSWORD, role=role,
                                    full_name=email.split("@")[0], phone="+8801712345678")
    EmailAddress.objects.create(user=user, email=email, verified=True, primary=True)
    return user


def image_upload(name="photo.jpg", fmt="JPEG", size=(400, 300), exif=True, mode="RGB"):
    """A real image file, with EXIF metadata (camera make + GPS-like tag) when asked."""
    buf = io.BytesIO()
    img = Image.new(mode, size, (200, 120, 140) if mode == "RGB" else (200, 120, 140, 128))
    kwargs = {}
    if exif and fmt in ("JPEG", "WEBP"):
        data = Image.Exif()
        data[0x010F] = "SecretCameraMaker"
        data[0x0131] = "SecretSoftware"
        kwargs["exif"] = data.tobytes()
    img.save(buf, fmt, **kwargs)
    ctype = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp",
             "GIF": "image/gif"}[fmt]
    return SimpleUploadedFile(name, buf.getvalue(), content_type=ctype)


@pytest.fixture
def customer(db):
    return make_user("customer@example.test")


@pytest.fixture
def other_customer(db):
    return make_user("other@example.test")


@pytest.fixture
def manager(db):
    return make_user("manager@example.test", Role.MANAGER)


@pytest.fixture
def owner(db):
    return make_user("owner@example.test", Role.OWNER)


@pytest.fixture
def artist(db):
    return Artist.objects.create(display_name="Mimy", is_default=True)


@pytest.fixture
def site_content(db, artist):
    Business.objects.create(slug="touchup", name_en="Mimy's Touchup", name_bn="মিমি'স টাচআপ")
    Business.objects.create(slug="ferry", name_en="Ferry", name_bn="ফেরি")
    TravelArea.objects.create(name_en="Nakla", name_bn="নকলা")
    service = Service.objects.create(
        slug="bridal-makeup", category="makeup", name_en="Bridal makeup",
        name_bn="ব্রাইডাল মেকআপ", starting_price_paisa=1_200_000, is_published=True)
    studio_only = Service.objects.create(
        slug="party-hairstyle", category="hair", name_en="Party hairstyle",
        name_bn="পার্টি হেয়ারস্টাইল", starting_price_paisa=150_000, is_published=True,
        offers_travel=False)
    Service.objects.create(
        slug="hidden-service", category="hair", name_en="Hidden", starting_price_paisa=100,
        is_published=False)
    GalleryItem.objects.create(category="makeup", service=service, image="portfolio/x.jpg",
                               title_en="Look", title_bn="লুক", alt_en="Bride", alt_bn="কনে",
                               is_published=True, is_featured=True)
    product = Product.objects.create(
        slug="silk-saree", category="saree", availability="ready", name_en="Silk saree",
        name_bn="সিল্ক শাড়ি", base_price_paisa=480_000, is_listed=True, is_featured=True)
    group = OptionGroup.objects.create(product=product, kind="colour", name_en="Colour",
                                       name_bn="রং")
    OptionValue.objects.create(group=group, label_en="Crimson", label_bn="লাল")
    Product.objects.create(slug="unlisted", category="kurti", availability="ready",
                           name_en="Unlisted", base_price_paisa=100, is_listed=False)
    return {"service": service, "studio_only": studio_only, "product": product}


@pytest.fixture
def today():
    return timezone.localdate()
