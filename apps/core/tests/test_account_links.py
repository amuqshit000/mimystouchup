"""Sign-in sits in the header for everyone; the staff dashboard link lives only in the footer."""

import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db

PAGES = ["core:home", "ferry:landing"]


def split(html):
    head, _, foot = html.partition("<footer")
    return head, foot


@pytest.mark.parametrize("page", PAGES)
def test_visitors_sign_in_at_the_top_and_staff_in_the_footer(client, page):
    head, foot = split(client.get(reverse(page)).content.decode())
    assert ">Sign in<" in head
    assert "Staff sign-in" not in head
    assert "Staff sign-in" in foot
    assert f"?next={reverse('dashboard:overview')}" in foot


@pytest.mark.parametrize("page", PAGES)
def test_staff_dashboard_link_is_only_in_the_footer(client, manager, page):
    client.force_login(manager)
    head, foot = split(client.get(reverse(page)).content.decode())
    dashboard = reverse("dashboard:overview")
    assert f'href="{dashboard}"' not in head          # not in the header or the phone menu
    assert "My account" in head                      # staff still have an account link up top
    assert f'href="{dashboard}"' in foot and "Staff dashboard" in foot


def test_customers_see_no_staff_link(client, customer):
    client.force_login(customer)
    head, foot = split(client.get(reverse("core:home")).content.decode())
    assert "My account" in head
    assert "Staff dashboard" not in foot and "Staff sign-in" not in foot
