import pytest
from django.urls import reverse
from django.utils import translation

PUBLIC_PAGES = [
    ("core:home", []),
    ("core:about", []),
    ("core:contact", []),
    ("beauty:service_list", []),
    ("beauty:service_detail", ["bridal-makeup"]),
    ("beauty:portfolio", []),
    ("beauty:availability", []),
    ("ferry:landing", []),
    ("ferry:product_detail", ["silk-saree"]),
    ("ferry:cart", []),
]


def url_for(name, args, lang):
    with translation.override(lang):
        return reverse(name, args=args)


@pytest.mark.parametrize("lang", ["en", "bn"])
@pytest.mark.parametrize(("name", "args"), PUBLIC_PAGES)
def test_public_pages_render_for_guests(client, site_content, name, args, lang):
    url = url_for(name, args, lang)
    assert url.startswith(f"/{lang}/")
    response = client.get(url)
    assert response.status_code == 200
    assert f'lang="{lang}"' in response.text


def test_root_redirects_to_language_prefix(client, site_content):
    response = client.get("/")
    assert response.status_code == 302
    assert response["Location"] in ("/en/", "/bn/")


def test_bangla_pages_use_bangla_copy_and_digits(client, site_content):
    response = client.get(url_for("beauty:service_detail", ["bridal-makeup"], "bn"))
    assert "ব্রাইডাল মেকআপ" in response.text
    assert "৳১২,০০০" in response.text


def test_english_price_format(client, site_content):
    response = client.get(url_for("beauty:service_detail", ["bridal-makeup"], "en"))
    assert "৳12,000" in response.text


def test_language_switch_keeps_page_and_brand(client, site_content):
    response = client.get(url_for("ferry:product_detail", ["silk-saree"], "en"))
    assert 'href="/bn/ferry/products/silk-saree/"' in response.text
    assert 'data-brand="ferry"' in response.text


def test_home_features_ferry_in_main_theme(client, site_content):
    response = client.get(url_for("core:home", [], "en"))
    assert 'data-brand="touchup"' in response.text
    assert reverse("ferry:landing") in response.text


@pytest.mark.parametrize(("name", "slug"), [
    ("beauty:service_detail", "hidden-service"),
    ("ferry:product_detail", "unlisted"),
])
def test_unpublished_content_is_not_public(client, site_content, name, slug):
    assert client.get(url_for(name, [slug], "en")).status_code == 404


def test_security_headers(client, site_content):
    response = client.get(url_for("core:home", [], "en"))
    assert "default-src 'self'" in response["Content-Security-Policy"]
    assert response["X-Frame-Options"] == "DENY"
    assert response["X-Content-Type-Options"] == "nosniff"


def test_htmx_portfolio_filter_returns_fragment(client, site_content):
    response = client.get(url_for("beauty:portfolio", [], "en") + "?category=makeup",
                          headers={"HX-Request": "true"})
    assert response.status_code == 200
    assert "<html" not in response.text


def test_language_switch_on_unprefixed_staff_pages(client, site_content, manager):
    client.force_login(manager)
    page = client.get("/admin/inbox/").text
    assert "/lang/bn/?next=%2Fadmin%2Finbox%2F" in page
    response = client.get("/lang/bn/", {"next": "/admin/inbox/"})
    assert response.status_code == 302 and response["Location"] == "/admin/inbox/"
    assert response.cookies["mt_language"].value == "bn"
    assert 'lang="bn"' in client.get("/admin/inbox/").text


def test_language_switch_translates_prefixed_pages_and_blocks_open_redirects(client,
                                                                             site_content):
    assert client.get("/lang/bn/", {"next": "/en/services/"})["Location"] == "/bn/services/"
    assert client.get("/lang/en/", {"next": "https://evil.example/x"})["Location"] == "/"
    assert client.get("/lang/xx/").status_code == 404
