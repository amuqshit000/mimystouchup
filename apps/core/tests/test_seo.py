import json
import re

import pytest
from django.urls import reverse
from django.utils import translation

from apps.core.models import Business

pytestmark = pytest.mark.django_db


def url(name, *args, lang="en"):
    with translation.override(lang):
        return reverse(name, args=args)


def test_canonical_and_language_alternates(client, site_content):
    page = client.get(url("beauty:service_detail", "bridal-makeup", lang="bn")).text
    assert '<link rel="canonical" href="http://testserver/bn/services/bridal-makeup/">' in page
    assert 'hreflang="en" href="http://testserver/en/services/bridal-makeup/"' in page
    assert 'hreflang="bn" href="http://testserver/bn/services/bridal-makeup/"' in page
    assert 'hreflang="x-default" href="http://testserver/en/services/bridal-makeup/"' in page
    assert 'content="bn_BD"' in page


@pytest.mark.parametrize("name", ["core:about", "core:contact", "beauty:service_list",
                                  "beauty:portfolio", "beauty:availability", "beauty:enquiry",
                                  "ferry:landing"])
def test_public_pages_have_their_own_description_and_are_indexable(client, site_content, name):
    page = client.get(url(name)).text
    description = re.search(r'<meta name="description" content="([^"]*)"', page).group(1)
    assert len(description) > 30
    assert 'name="robots" content="index, follow"' in page


def test_private_pages_are_not_indexed(client, site_content, customer, manager):
    assert "noindex" in client.get(url("account_login")).text
    client.force_login(customer)
    assert "noindex" in client.get(url("account:overview")).text
    client.force_login(manager)
    assert "noindex" in client.get(reverse("dashboard:inbox")).text


def test_home_description_comes_from_the_business_when_set(client, site_content):
    Business.objects.filter(slug="touchup").update(
        meta_description_en="Mymensingh bridal makeup by Mimy, studio or your venue.")
    page = client.get(url("core:home")).text
    assert 'content="Mymensingh bridal makeup by Mimy, studio or your venue."' in page


def test_business_structured_data_lists_only_real_details(client, site_content):
    Business.objects.filter(slug="touchup").update(contact_phone="+8801700000000",
                                                   instagram_url="https://instagram.com/x")
    page = client.get(url("core:home")).text
    raw = re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S).group(1)
    data = json.loads(raw)
    assert data["@type"] == "BeautySalon" and data["telephone"] == "+8801700000000"
    assert data["sameAs"] == ["https://instagram.com/x"]
    assert "address" not in data and "email" not in data  # blanks are left out
    assert {"Nakla"} == {a["name"] for a in data["areaServed"]}


def test_structured_data_cannot_break_out_of_the_script(client, site_content):
    Business.objects.filter(slug="touchup").update(meta_description_en="</script><b>x")
    page = client.get(url("core:home")).text
    assert "</script><b>" not in page


def test_sitemap_lists_both_languages_and_only_public_items(client, site_content):
    response = client.get("/sitemap.xml")
    assert response.status_code == 200
    xml = response.text
    assert "http://testserver/en/services/bridal-makeup/" in xml
    assert "http://testserver/bn/services/bridal-makeup/" in xml
    assert 'hreflang="x-default"' in xml
    assert "/ferry/products/silk-saree/" in xml
    assert "hidden-service" not in xml and "unlisted" not in xml
    assert "/account/" not in xml and "/admin/" not in xml


def test_robots_txt_blocks_private_areas_and_points_to_the_sitemap(client):
    text = client.get("/robots.txt").text
    for path in ("/admin/", "/system-admin/", "/private/", "/en/account/", "/bn/auth/"):
        assert f"Disallow: {path}" in text
    assert "Sitemap: http://testserver/sitemap.xml" in text


def test_link_preview_image_on_service_page(client, site_content):
    page = client.get(url("beauty:service_list")).text
    assert '<meta property="og:image" content="http://testserver/media/portfolio/x.jpg">' in page


def test_health_check(client, db):
    response = client.get("/healthz/")
    assert response.status_code == 200 and response.json() == {"status": "ok"}
    assert "no-cache" in response["Cache-Control"]
