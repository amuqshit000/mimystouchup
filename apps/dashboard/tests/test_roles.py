import pytest
from django.urls import reverse

from apps.accounts.models import Role
from apps.audit.models import AuditEvent


@pytest.mark.django_db
def test_dashboard_requires_sign_in(client):
    response = client.get(reverse("dashboard:overview"))
    assert response.status_code == 302


@pytest.mark.parametrize(("who", "expected"), [
    ("customer", 403), ("manager", 200), ("owner", 200)])
@pytest.mark.django_db
def test_dashboard_access_by_role(client, request, who, expected):
    client.force_login(request.getfixturevalue(who))
    assert client.get(reverse("dashboard:overview")).status_code == expected
    assert client.get(reverse("dashboard:section", args=["inbox"])).status_code == expected


@pytest.mark.parametrize(("who", "expected"), [
    ("customer", 403), ("manager", 403), ("owner", 200)])
@pytest.mark.django_db
def test_role_management_is_owner_only(client, request, who, expected):
    client.force_login(request.getfixturevalue(who))
    assert client.get(reverse("dashboard:roles")).status_code == expected


@pytest.mark.django_db
def test_manager_cannot_change_roles(client, manager, customer):
    client.force_login(manager)
    response = client.post(reverse("dashboard:change_role", args=[customer.pk]),
                           {"role": Role.OWNER})
    assert response.status_code == 403
    customer.refresh_from_db()
    assert customer.role == Role.CUSTOMER


@pytest.mark.django_db
def test_owner_changes_role_with_audit(client, owner, customer):
    client.force_login(owner)
    response = client.post(reverse("dashboard:change_role", args=[customer.pk]),
                           {"role": Role.MANAGER})
    assert response.status_code == 302
    customer.refresh_from_db()
    assert customer.role == Role.MANAGER and customer.is_staff
    event = AuditEvent.objects.get(action="user.role_changed")
    assert event.actor == owner
    assert event.before == {"role": "customer"} and event.after == {"role": "manager"}


@pytest.mark.django_db
def test_owner_cannot_change_own_role(client, owner):
    client.force_login(owner)
    client.post(reverse("dashboard:change_role", args=[owner.pk]), {"role": Role.CUSTOMER})
    owner.refresh_from_db()
    assert owner.role == Role.OWNER


@pytest.mark.django_db
def test_role_change_rejects_get_and_bad_role(client, owner, customer):
    client.force_login(owner)
    url = reverse("dashboard:change_role", args=[customer.pk])
    assert client.get(url).status_code == 405
    client.post(url, {"role": "superuser"})
    customer.refresh_from_db()
    assert customer.role == Role.CUSTOMER


@pytest.mark.parametrize(("who", "index", "users"), [
    ("customer", 302, None), ("manager", 200, 403), ("owner", 200, 200)])
@pytest.mark.django_db
def test_system_admin_access(client, request, who, index, users):
    client.force_login(request.getfixturevalue(who))
    assert client.get(reverse("admin:index")).status_code == index
    if users is not None:
        assert client.get(reverse("admin:accounts_user_changelist")).status_code == users
        assert client.get(reverse("admin:beauty_service_changelist")).status_code == 200


@pytest.mark.django_db
def test_audit_events_are_append_only(owner, customer):
    event = AuditEvent.objects.create(actor=owner, action="x", target_type="t", target_id="1")
    event.action = "changed"
    with pytest.raises(ValueError):
        event.save()


@pytest.mark.django_db
def test_help_page_and_content_links(client, manager, customer):
    from apps.core.tests.test_accessibility import audit

    client.force_login(manager)
    page = client.get(reverse("dashboard:help"))
    assert page.status_code == 200 and "Staff guide" in page.text
    assert audit(page.text) == []
    response = client.get(reverse("dashboard:section", args=["services"]))
    assert response["Location"] == reverse("admin:beauty_service_changelist")
    client.force_login(customer)
    assert client.get(reverse("dashboard:help")).status_code == 403
