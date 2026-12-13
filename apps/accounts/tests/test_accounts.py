import re

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import translation

from apps.accounts.models import Role, User
from apps.conftest import PASSWORD


def en(name, *args):
    with translation.override("en"):
        return reverse(name, args=args)


@pytest.mark.django_db
def test_signup_requires_phone(client):
    response = client.post(en("account_signup"), {
        "full_name": "Test Bride", "email": "bride@example.test",
        "password1": "a-long-password-1", "password2": "a-long-password-1",
    })
    assert response.status_code == 200
    assert not User.objects.filter(email="bride@example.test").exists()


@pytest.mark.django_db
def test_signup_creates_customer_and_requires_email_verification(client):
    response = client.post(en("account_signup"), {
        "full_name": "Test Bride", "email": "Bride@Example.test", "phone": "01712345678",
        "password1": "a-long-password-1", "password2": "a-long-password-1",
    })
    assert response.status_code == 302
    user = User.objects.get(email="bride@example.test")
    assert user.role == Role.CUSTOMER
    assert not user.is_staff
    assert user.phone.as_e164 == "+8801712345678"
    assert user.profile.preferred_language == "en"
    assert len(mail.outbox) == 1
    assert "bride@example.test" in mail.outbox[0].to

    # Not verified yet: signing in is blocked and the account page is not reachable.
    client.logout()
    client.post(en("account_login"), {"login": "bride@example.test",
                                      "password": "a-long-password-1"})
    assert client.get(en("account:overview")).status_code == 302

    # Follow the verification link from the captured email.
    key_url = re.search(r"https?://[^\s]+/auth/confirm-email/[^\s]+/", mail.outbox[0].body)
    assert key_url
    path = key_url.group(0).split("testserver", 1)[-1]
    client.post(path)
    client.post(en("account_login"), {"login": "bride@example.test",
                                      "password": "a-long-password-1"})
    assert client.get(en("account:overview")).status_code == 200


@pytest.mark.django_db
def test_signup_cannot_grant_staff_role(client):
    client.post(en("account_signup"), {
        "full_name": "Sneaky", "email": "sneaky@example.test", "phone": "01712345679",
        "password1": "a-long-password-1", "password2": "a-long-password-1",
        "role": "owner", "is_staff": "on",
    })
    user = User.objects.get(email="sneaky@example.test")
    assert user.role == Role.CUSTOMER and not user.is_staff


@pytest.mark.parametrize("section", ["overview", "enquiries", "orders", "messages", "invoices"])
@pytest.mark.django_db
def test_account_pages_require_sign_in(client, section):
    url = en(f"account:{section}")
    response = client.get(url)
    assert response.status_code == 302
    assert en("account_login") in response["Location"]
    assert "next=" in response["Location"]


@pytest.mark.django_db
def test_customer_can_update_profile(client, customer):
    client.force_login(customer)
    response = client.post(en("account:overview"), {
        "full_name": "New Name", "phone": "01812345678", "preferred_language": "bn"})
    assert response.status_code == 302
    assert response["Location"].startswith("/bn/account/")
    customer.refresh_from_db()
    assert customer.full_name == "New Name"
    assert customer.profile.preferred_language == "bn"


@pytest.mark.django_db
def test_password_login_with_email(client, customer):
    response = client.post(en("account_login"), {"login": customer.email, "password": PASSWORD})
    assert response.status_code == 302
    assert client.get(en("account:overview")).status_code == 200
