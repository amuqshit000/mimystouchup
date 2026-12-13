import io

import pytest
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.template import Context, Template
from django.urls import reverse
from django.utils import translation
from PIL import Image

from apps.beauty.models import Service
from apps.core.images import VARIANT_WIDTHS, srcset_for, variant_name
from apps.core.models import Business

pytestmark = pytest.mark.django_db


def phone_photo(size=(3000, 2000), orientation=6, mode="RGB", fmt="JPEG"):
    """A photo like a phone produces: EXIF orientation, camera make and GPS info."""
    img = Image.new(mode, size, (180, 90, 120) if mode == "RGB" else (180, 90, 120, 100))
    buf = io.BytesIO()
    if fmt == "JPEG":
        exif = Image.Exif()
        exif[0x0112] = orientation  # rotate 90° when displayed
        exif[0x010F] = "SecretPhoneMaker"
        exif[0x8825] = {2: (23.0, 45.0, 0.0), 4: (90.0, 24.0, 0.0)}  # GPS lat/long
        img.save(buf, fmt, exif=exif.tobytes())
    else:
        img.save(buf, fmt)
    return SimpleUploadedFile(f"IMG_0001.{fmt.lower()}", buf.getvalue(),
                              content_type=f"image/{fmt.lower()}")


def make_service(image):
    return Service.objects.create(slug="s", category="makeup", name_en="S",
                                  starting_price_paisa=100, image=image)


def test_uploads_are_rotated_stripped_and_capped():
    service = make_service(phone_photo())
    with default_storage.open(service.image.name, "rb") as fh:
        data = fh.read()
    assert b"SecretPhoneMaker" not in data
    with Image.open(io.BytesIO(data)) as img:
        assert not img.getexif()  # no orientation, camera or GPS data left
        assert img.size == (1600, 2400)  # turned upright, long side capped at 2400
        assert img.format == "JPEG"


def test_resized_copies_are_made_and_listed_in_srcset():
    service = make_service(phone_photo(orientation=1))  # 2400 x 1600 after capping
    for width in VARIANT_WIDTHS:
        assert default_storage.exists(variant_name(service.image.name, width))
    srcset = srcset_for(service.image)
    assert "480w" in srcset and "960w" in srcset and "1600w" in srcset
    html = Template('{% load core_tags %}{% responsive_img s.image alt="Bride" %}').render(
        Context({"s": service}))
    assert 'srcset="' in html and 'alt="Bride"' in html and 'loading="lazy"' in html


def test_small_images_are_not_upscaled():
    service = make_service(phone_photo(size=(600, 400), orientation=1))
    assert default_storage.exists(variant_name(service.image.name, 480))
    assert not default_storage.exists(variant_name(service.image.name, 960))


def test_transparent_logos_stay_png():
    business = Business.objects.create(slug="touchup", name_en="Mimy's Touchup")
    business.logo = phone_photo(size=(800, 300), mode="RGBA", fmt="PNG")
    business.save()
    assert business.logo.name.endswith(".png")
    with default_storage.open(business.logo.name, "rb") as fh, Image.open(fh) as img:
        assert img.mode == "RGBA"


def test_about_page_uses_editable_text_and_portrait(client, site_content):
    business = Business.objects.get(slug="touchup")
    business.about_en = "First paragraph.\r\n\r\nSecond   paragraph\nwraps."
    business.portrait = phone_photo(size=(1200, 1500), orientation=1)
    business.portrait_alt_en = "Mimy smiling in her studio"
    business.save()
    with translation.override("en"):
        page = client.get(reverse("core:about")).text
    assert "<p>First paragraph.</p>" in page and "<p>Second paragraph wraps.</p>" in page
    assert 'alt="Mimy smiling in her studio"' in page
    assert "photo coming soon" not in page


def test_about_page_falls_back_to_default_copy(client, site_content):
    with translation.override("bn"):
        page = client.get(reverse("core:about")).text
    assert page.count("<p>") >= 3  # the three default paragraphs
    assert 'class="placeholder-img aspect-[4/5]' in page  # portrait placeholder
