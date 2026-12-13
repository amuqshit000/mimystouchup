import io

import pytest
from django.core.files.storage import default_storage
from django.urls import reverse
from PIL import Image

from apps.beauty.models import GalleryItem
from apps.core.tests.test_images import phone_photo

pytestmark = pytest.mark.django_db


def look(**extra):
    return GalleryItem.objects.create(category="makeup", title_en="Red and gold",
                                      alt_en="Bride in red", image=phone_photo((900, 1200)),
                                      is_published=True, **extra)


def test_before_after_slider_only_for_looks_with_a_before_photo(client):
    look()
    page = client.get(reverse("beauty:portfolio")).content.decode()
    assert "data-compare" not in page

    look(before_image=phone_photo((900, 1200)), before_alt_en="The same bride before makeup")
    page = client.get(reverse("beauty:portfolio")).content.decode()
    assert page.count("data-compare") == 1
    assert "The same bride before makeup" in page          # the before photo's description
    assert 'aria-label="Compare before and after: Red and gold"' in page
    assert 'type="range"' in page                          # usable with the keyboard


def test_before_photos_are_cleaned_like_other_public_photos():
    item = look(before_image=phone_photo((900, 1200)))
    with default_storage.open(item.before_image.name, "rb") as fh:
        data = fh.read()
    assert b"SecretPhoneMaker" not in data                  # camera and GPS data removed
    with Image.open(io.BytesIO(data)) as img:
        assert not img.getexif()
