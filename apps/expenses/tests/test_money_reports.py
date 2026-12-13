"""Phase 11: expenses, money received for beauty bookings, and the reports."""

from datetime import date, timedelta

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from apps.audit.models import AuditEvent
from apps.core.models import Business
from apps.core.tests.test_accessibility import booked  # noqa: F401 (fixture)
from apps.dashboard.reports import Period, report
from apps.expenses.models import Expense
from apps.ferry.orders import cancel_order
from apps.ferry.tests.test_cart import shop  # noqa: F401 (fixture)
from apps.payments.models import BookingReceipt
from apps.payments.receipts import record_receipt, void_receipt
from apps.payments.services import (
    PaymentError,
    advance_fulfilment,
    record_cash,
    record_refund,
    verify_payment,
)
from apps.payments.tests.test_payments import make_order, pay

pytestmark = pytest.mark.django_db


def this_month() -> Period:
    today = timezone.localdate()
    return Period(today.replace(day=1), today)


def brand(data, slug):
    return next(row for row in data["brands"] if row["business"].slug == slug)


# --- money received for beauty bookings ----------------------------------------------------------

def test_recording_beauty_payments_updates_the_invoice(client, manager, booked):  # noqa: F811
    _request, _other, invoice = booked
    total = invoice.total_paisa
    client.force_login(manager)
    page = client.get(invoice.get_staff_url()).text
    assert "Money received" in page
    response = client.post(reverse("dashboard:receipt_action", args=[invoice.reference]), {
        "action": "record", "amount_taka": "2000", "method": "cash",
        "received_on": timezone.localdate().isoformat()})
    assert response.status_code == 302
    invoice.refresh_from_db()
    assert invoice.verified_paisa == 200_000
    assert invoice.balance_due_paisa == total - 200_000
    assert AuditEvent.objects.filter(action="receipt.recorded").exists()
    too_much = client.post(reverse("dashboard:receipt_action", args=[invoice.reference]), {
        "action": "record", "amount_taka": str(total), "method": "cash",
        "received_on": timezone.localdate().isoformat()})
    assert too_much.status_code == 400 and "more than the balance due" in too_much.text
    no_trx = client.post(reverse("dashboard:receipt_action", args=[invoice.reference]), {
        "action": "record", "amount_taka": "100", "method": "bkash",
        "received_on": timezone.localdate().isoformat()})
    assert no_trx.status_code == 400


def test_mistakes_are_voided_not_deleted(manager, booked):  # noqa: F811
    _request, _other, invoice = booked
    receipt = record_receipt(invoice_reference=invoice.reference, staff=manager,
                             amount_paisa=100_000, method="bkash", reference="8ab3 kl9x2p",
                             received_on=timezone.localdate())
    assert receipt.reference == "8AB3KL9X2P"
    with pytest.raises(PaymentError, match="already been recorded"):
        record_receipt(invoice_reference=invoice.reference, staff=manager, amount_paisa=1_000,
                       method="bkash", reference="8AB3KL9X2P", received_on=timezone.localdate())
    assert void_receipt(receipt_id=receipt.pk, staff=manager, reason="Wrong booking")
    assert not void_receipt(receipt_id=receipt.pk, staff=manager, reason="again")
    assert BookingReceipt.objects.count() == 1
    invoice.refresh_from_db()
    assert invoice.verified_paisa == 0


def test_future_dates_and_ferry_invoices_are_refused(client, shop, customer, manager,  # noqa: F811
                                                      booked):  # noqa: F811
    _request, _other, invoice = booked
    with pytest.raises(PaymentError):
        record_receipt(invoice_reference=invoice.reference, staff=manager, amount_paisa=100,
                       method="cash", received_on=timezone.localdate() + timedelta(days=1))
    order = make_order(Client(), shop, customer)
    with pytest.raises(PaymentError, match="Payments page"):
        record_receipt(invoice_reference=order.current_invoice.reference, staff=manager,
                       amount_paisa=100, method="cash", received_on=timezone.localdate())


def test_customers_cannot_record_payments(client, customer, booked):  # noqa: F811
    _request, _other, invoice = booked
    client.force_login(customer)
    response = client.post(reverse("dashboard:receipt_action", args=[invoice.reference]), {
        "action": "record", "amount_taka": "100", "method": "cash",
        "received_on": timezone.localdate().isoformat()})
    assert response.status_code == 403


# --- expenses ---------------------------------------------------------------------------------

def test_staff_record_edit_and_delete_expenses(client, manager, booked):  # noqa: F811
    request, _other, _invoice = booked
    touchup = Business.objects.get(slug="touchup")
    client.force_login(manager)
    today = timezone.localdate()
    response = client.post(reverse("dashboard:expenses"), {
        "business": touchup.pk, "spent_on": today.isoformat(), "amount_taka": "350.50",
        "category": "travel", "method": "cash", "description": "CNG to the venue",
        "reference": request.reference.lower()})
    assert response.status_code == 302
    expense = Expense.objects.get()
    assert (expense.amount_paisa, expense.request, expense.created_by) == (35_050, request,
                                                                           manager)
    page = client.get(reverse("dashboard:expenses")).text
    assert "CNG to the venue" in page and "৳350.50" in page
    ferry = Business.objects.get(slug="ferry")
    wrong = client.post(reverse("dashboard:expense_edit", args=[expense.pk]), {
        "business": ferry.pk, "spent_on": today.isoformat(), "amount_taka": "350.50",
        "category": "travel", "method": "cash", "description": "CNG",
        "reference": request.reference})
    assert wrong.status_code == 200 and "belongs to the other business" in wrong.text
    future = client.post(reverse("dashboard:expenses"), {
        "business": touchup.pk, "spent_on": (today + timedelta(days=2)).isoformat(),
        "amount_taka": "10", "category": "other", "method": "cash", "description": "x"})
    assert "can&#x27;t be in the future" in future.text
    csv = client.get(reverse("dashboard:expenses") + "?format=csv")
    assert csv["Content-Type"].startswith("text/csv")
    assert "CNG to the venue" in csv.content.decode("utf-8-sig")
    client.post(reverse("dashboard:expense_delete", args=[expense.pk]))
    assert not Expense.objects.exists()
    deleted = AuditEvent.objects.get(action="expense.deleted")
    assert deleted.before["amount_paisa"] == 35_050


def test_csv_cells_cannot_become_formulas(client, manager, site_content):
    Expense.objects.create(business=Business.objects.get(slug="ferry"),
                           spent_on=timezone.localdate(), category="other",
                           description="=HYPERLINK(\"x\")", amount_paisa=100, created_by=manager)
    client.force_login(manager)
    body = client.get(reverse("dashboard:expenses") + "?format=csv").content.decode("utf-8-sig")
    assert "'=HYPERLINK" in body


def test_customers_cannot_see_money_pages(client, customer):
    client.force_login(customer)
    for name in ("dashboard:expenses", "dashboard:reports"):
        assert client.get(reverse(name)).status_code == 403


# --- reports -------------------------------------------------------------------------------------

def test_report_separates_invoiced_received_outstanding_and_expenses(  # noqa: PLR0915
        client, shop, customer, manager, booked):  # noqa: F811
    _request, _other, invoice = booked
    today = timezone.localdate()
    touchup = Business.objects.get(slug="touchup")
    ferry = Business.objects.get(slug="ferry")
    record_receipt(invoice_reference=invoice.reference, staff=manager, amount_paisa=300_000,
                   method="cash", received_on=today)
    Expense.objects.create(business=touchup, spent_on=today, category="supplies",
                           description="Foundation", amount_paisa=50_000, created_by=manager)
    # Ferry: COD order ৳4,920: ৳1,560 advance by bKash, ৳3,360 cash on delivery.
    order = make_order(Client(), shop, customer)
    verify_payment(payment_id=pay(order, customer).pk, staff=manager)
    Expense.objects.create(business=ferry, spent_on=today, category="delivery",
                           description="Courier", amount_paisa=12_000, created_by=manager)

    data = report(this_month())
    t, f = brand(data, "touchup"), brand(data, "ferry")
    assert t["figures"].invoiced == invoice.total_paisa
    assert (t["figures"].received_cash, t["figures"].expenses) == (300_000, 50_000)
    assert t["figures"].net_cash == 250_000
    assert t["outstanding"].other_due == invoice.total_paisa - 300_000
    assert (f["figures"].invoiced, f["figures"].received_bkash) == (492_000, 156_000)
    assert f["figures"].net_cash == 156_000 - 12_000
    assert (f["outstanding"].cod_to_collect, f["outstanding"].other_due) == (336_000, 0)
    assert data["total"].received == 456_000

    # Dispatched; the courier hands over the cash: waiting to reconcile, then received.
    advance_fulfilment(reference=order.request.reference, staff=manager, step="packed")
    advance_fulfilment(reference=order.request.reference, staff=manager, step="dispatched",
                       carrier="Steadfast")
    payment = record_cash(reference=order.request.reference, staff=manager,
                          amount_paisa=336_000, courier="Steadfast")
    f = brand(report(this_month()), "ferry")
    assert (f["outstanding"].cod_to_collect, f["outstanding"].cash_to_reconcile) == (0, 336_000)
    verify_payment(payment_id=payment.pk, staff=manager)
    f = brand(report(this_month()), "ferry")
    assert f["figures"].received_cash == 336_000 and f["outstanding"].total == 0

    # Only one business, and a period without activity.
    only = report(this_month(), "ferry")
    assert [row["business"].slug for row in only["brands"]] == ["ferry"]
    empty = report(Period(date(2020, 1, 1), date(2020, 1, 31)))
    assert empty["total"].invoiced == 0 and empty["total"].net_cash == 0


def test_cancelled_orders_drop_out_and_refunds_count(client, shop, customer,  # noqa: F811
                                                      manager):
    order = make_order(Client(), shop, customer)
    verify_payment(payment_id=pay(order, customer).pk, staff=manager)
    cancel_order(reference=order.request.reference, staff=manager)
    record_refund(reference=order.request.reference, staff=manager, amount_paisa=156_000,
                  method="bkash")
    f = brand(report(this_month()), "ferry")
    assert f["figures"].invoiced == 0
    assert (f["figures"].received, f["figures"].refunds, f["figures"].net_cash) == (156_000,
                                                                                    156_000, 0)
    assert f["outstanding"].total == 0


def test_months_are_split_in_bangladesh_time(manager, site_content):
    ferry = Business.objects.get(slug="ferry")
    Expense.objects.create(business=ferry, spent_on=date(2026, 1, 31), category="other",
                           description="Jan", amount_paisa=1_000, created_by=manager)
    Expense.objects.create(business=ferry, spent_on=date(2026, 2, 1), category="other",
                           description="Feb", amount_paisa=2_000, created_by=manager)
    data = report(Period(date(2026, 1, 15), date(2026, 3, 10)), "ferry")
    months = [(m.month, fig.expenses) for m, fig in brand(data, "ferry")["monthly"]]
    assert months == [(1, 1_000), (2, 2_000), (3, 0)]


def test_reports_page_and_csv(client, manager, booked):  # noqa: F811
    client.force_login(manager)
    for query in ("", "?period=last_month", "?period=this_year&brand=touchup",
                  "?period=custom&start=2026-01-01&end=2026-03-31", "?period=bogus"):
        assert client.get(reverse("dashboard:reports") + query).status_code == 200
    csv = client.get(reverse("dashboard:reports") + "?period=this_year&format=csv")
    body = csv.content.decode("utf-8-sig")
    assert body.splitlines()[0].startswith("Business,Month,Invoiced")
    assert "Mimy's Touchup" in body and "Ferry" in body


@pytest.mark.parametrize("lang", ["en", "bn"])
def test_business_tool_pages_pass_the_accessibility_audit(client, manager, booked, lang):  # noqa: F811
    from apps.core.tests.test_accessibility import audit

    _request, _other, invoice = booked
    client.force_login(manager)
    client.cookies["mt_language"] = lang
    pages = {name: client.get(reverse(name)).text for name in (
        "dashboard:reviews", "dashboard:promotions", "dashboard:promotion_new",
        "dashboard:expenses", "dashboard:reports")}
    pages["invoice"] = client.get(invoice.get_staff_url()).text
    assert {name: audit(html) for name, html in pages.items() if audit(html)} == {}
