import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings

from apps.accounts.models import Role
from apps.beauty.models import Artist, Service, TravelArea
from apps.conftest import make_user
from apps.core.management.commands.launch_check import run_checks
from apps.core.models import Business

pytestmark = pytest.mark.django_db

LIVE = {
    "DEBUG": False, "SECRET_KEY": "k" * 50, "SITE_URL": "https://mimystouchup.com",
    "ALLOWED_HOSTS": ["mimystouchup.com"], "EMAIL_HOST": "smtp.provider.example",
    "EMAIL_BACKEND": "django.core.mail.backends.smtp.EmailBackend",
    "DEFAULT_FROM_EMAIL": "Mimy's Touchup <hello@mimystouchup.com>",
}


def test_setup_site_creates_structure_only_and_never_overwrites():
    call_command("setup_site")
    assert Business.objects.count() == 2 and TravelArea.objects.count() == 3
    assert Artist.default().display_name == "Mimy"
    assert Service.objects.count() == 8 and not Service.objects.published().exists()
    Business.objects.filter(slug="touchup").update(tagline_en="Edited by Mimy")
    Service.objects.filter(slug="bridal-makeup").update(starting_price_paisa=1)
    call_command("setup_site")
    assert Business.touchup().tagline_en == "Edited by Mimy"
    assert Service.objects.get(slug="bridal-makeup").starting_price_paisa == 1
    assert Service.objects.count() == 8


def test_setup_site_links_the_artist_to_mimys_account():
    user = make_user("mimy.real@gmail.example")
    call_command("setup_site", artist_email="mimy.real@gmail.example")
    user.refresh_from_db()
    assert Artist.default().user == user and user.role == Role.MANAGER and user.is_staff


@override_settings(DEBUG=False)
def test_seed_demo_refuses_to_run_on_a_live_site():
    with pytest.raises(CommandError):
        call_command("seed_demo")


@override_settings(**LIVE)
def test_launch_check_passes_for_a_ready_site():
    call_command("setup_site")
    Business.objects.filter(slug="touchup").update(
        contact_phone="+8801700000000", contact_email="hello@mimystouchup.com")
    Service.objects.filter(slug="bridal-makeup").update(is_published=True)
    make_user("owner@mimystouchup.com", Role.OWNER)
    block, warn = run_checks()
    assert block == []
    assert any("portrait" in w for w in warn)


@override_settings(**LIVE)
def test_launch_check_blocks_demo_data_and_missing_contact():
    call_command("setup_site")
    Business.objects.update(contact_phone="", whatsapp_number="", messenger_url="")
    make_user("customer.one@example.test")
    block, _warn = run_checks()
    text = " ".join(block)
    assert "demo accounts" in text and "No owner" in text
    assert "No phone, WhatsApp or Messenger" in text and "No published services" in text


def test_launch_check_blocks_development_settings():
    block, _warn = run_checks()
    assert any("DEBUG" in b or "SITE_URL" in b for b in block)


def test_server_error_page_needs_no_database_or_context():
    from django.template import loader

    html = loader.get_template("500.html").render()
    assert "Something went wrong" in html and "reference" not in html  # no ID without a request


@pytest.mark.parametrize(("header", "count", "expected"), [
    ("203.0.113.9", 1, "203.0.113.9"),
    ("6.6.6.6, 203.0.113.9", 1, "203.0.113.9"),  # a client can't forge the proxy's entry
    ("203.0.113.9, 10.0.0.2", 2, "203.0.113.9"),
    ("not-an-ip", 1, "172.18.0.5"),
    ("", 1, "172.18.0.5"),
])
def test_proxy_client_ip(rf, settings, header, count, expected):
    from apps.core.middleware import ProxyClientIPMiddleware

    settings.TRUSTED_PROXY_COUNT = count
    request = rf.get("/", REMOTE_ADDR="172.18.0.5", HTTP_X_FORWARDED_FOR=header)
    ProxyClientIPMiddleware(lambda r: r)(request)
    assert request.META["REMOTE_ADDR"] == expected


def test_launch_check_prints_on_a_windows_console():
    """A cp1252 console can't encode ✗ or →; the command must still print its list, not crash."""
    import io

    raw = io.BytesIO()
    console = io.TextIOWrapper(raw, encoding="cp1252")
    with pytest.raises(SystemExit):  # the demo site still has blockers
        call_command("launch_check", stdout=console)
    console.flush()
    assert b"Blocks the launch" in raw.getvalue()


def test_setup_site_fills_contact_and_policy_only_where_blank_or_placeholder():
    from apps.core import site_defaults

    call_command("setup_site")
    ferry = Business.objects.get(slug="ferry")
    assert ferry.whatsapp_number == site_defaults.WHATSAPP
    assert ferry.contact_email == site_defaults.EMAIL
    assert ferry.policies_en == site_defaults.POLICY_EN and ferry.policies_bn
    # Demo placeholders are replaced; Mimy's own edits are kept.
    Business.objects.filter(slug="ferry").update(
        policies_en="[demo] old", contact_email="ferry@shop.test", contact_phone="01700000000")
    call_command("setup_site")
    ferry.refresh_from_db()
    assert ferry.policies_en == site_defaults.POLICY_EN
    assert ferry.contact_email == site_defaults.EMAIL
    assert ferry.contact_phone == "01700000000"
