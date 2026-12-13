"""The default site is English only (BANGLA_ENABLED is off): no /bn/ pages, no language
switchers, no hreflang alternates, and emails in English whatever the saved preference."""

import pytest
from django.test import override_settings

from apps.accounts.models import CustomerProfile
from apps.notifications.outbox import user_language

pytestmark = pytest.mark.django_db

ENGLISH_ONLY = override_settings(LANGUAGES=[("en", "English")], BANGLA_ENABLED=False)


@ENGLISH_ONLY
def test_bangla_pages_are_gone_and_switchers_hidden(client, site_content):
    assert client.get("/bn/").status_code == 404
    page = client.get("/en/")
    assert page.status_code == 200
    assert "বাংলা" not in page.text and 'hreflang="bn"' not in page.text
    assert client.get("/lang/bn/?next=/en/").status_code == 404


@ENGLISH_ONLY
def test_a_bangla_cookie_or_browser_still_gets_english(client, site_content, manager):
    client.cookies["mt_language"] = "bn"
    page = client.get("/", HTTP_ACCEPT_LANGUAGE="bn")
    assert page["Location"].startswith("/en/")
    client.force_login(manager)
    dashboard = client.get("/admin/")
    assert "Overview" in dashboard.text and "বাংলা" not in dashboard.text


@ENGLISH_ONLY
def test_emails_and_profile_are_english_only(client, customer):
    CustomerProfile.objects.update_or_create(user=customer,
                                             defaults={"preferred_language": "bn"})
    customer.refresh_from_db()
    assert user_language(customer) == "en"
    client.force_login(customer)
    page = client.get("/en/account/")
    assert "Preferred language" not in page.text
    response = client.post("/en/account/", {"full_name": "Rumana Akter",
                                            "phone": "01712345678"})
    assert response.status_code == 302 and response["Location"].startswith("/en/")
