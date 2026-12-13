"""Money reports for both businesses, by brand and date (Bangladesh time).

For a period:
- invoiced: current invoices issued in the period (a cancelled invoice drops out; an amended
  one is counted on the date of the amended invoice), and the discounts on them;
- received: verified Ferry payments (bKash, and courier cash once reconciled) on the day they
  were verified, and money Mimy recorded for beauty bookings on the day it was received;
- refunds paid and expenses;
- net cash = received - refunds - expenses.

Outstanding is shown separately and is as of now, not for the period: cash on delivery still
to collect or reconcile, and other balances due on current invoices.
"""

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

from django.db.models import Count, Q, Sum
from django.utils import timezone

from apps.billing.models import Invoice
from apps.core.models import Business
from apps.expenses.models import Expense
from apps.ferry.models import FerryOrder
from apps.payments.models import BookingReceipt, Obligation, Payment, Refund
from apps.reviews.models import Review


@dataclass(frozen=True)
class Period:
    start: date
    end: date  # inclusive

    @property
    def start_at(self) -> datetime:
        return timezone.make_aware(datetime.combine(self.start, time.min))

    @property
    def end_before(self) -> datetime:
        return timezone.make_aware(datetime.combine(self.end + timedelta(days=1), time.min))

    @property
    def months(self) -> list[date]:
        first, months = self.start.replace(day=1), []
        while first <= self.end:
            months.append(first)
            first = date(first.year + first.month // 12, first.month % 12 + 1, 1)
        return months


@dataclass
class Figures:
    invoiced: int = 0
    invoice_count: int = 0
    discounts: int = 0
    received_bkash: int = 0
    received_cash: int = 0
    received_bank: int = 0
    refunds: int = 0
    expenses: int = 0
    expenses_by_category: dict = field(default_factory=dict)

    @property
    def received(self) -> int:
        return self.received_bkash + self.received_cash + self.received_bank

    @property
    def net_cash(self) -> int:
        return self.received - self.refunds - self.expenses

    def add(self, other: "Figures") -> "Figures":
        categories = dict(self.expenses_by_category)
        for key, value in other.expenses_by_category.items():
            categories[key] = categories.get(key, 0) + value
        return Figures(**{name: getattr(self, name) + getattr(other, name) for name in (
            "invoiced", "invoice_count", "discounts", "received_bkash", "received_cash",
            "received_bank", "refunds", "expenses")}, expenses_by_category=categories)


@dataclass
class Outstanding:
    cod_to_collect: int = 0  # cash on delivery not yet handed over by the courier
    cash_to_reconcile: int = 0  # recorded courier cash waiting for Mimy to reconcile
    other_due: int = 0  # bKash advances/balances and beauty balances on current invoices
    payments_to_check: int = 0  # bKash transaction IDs waiting to be verified

    @property
    def total(self) -> int:
        return self.cod_to_collect + self.other_due


def _sum(queryset, name="amount_paisa") -> int:
    return queryset.aggregate(total=Sum(name))["total"] or 0


def figures(business: Business, period: Period) -> Figures:
    invoices = Invoice.objects.filter(business=business, status=Invoice.Status.ISSUED,
                                      issued_at__gte=period.start_at,
                                      issued_at__lt=period.end_before)
    data = invoices.aggregate(total=Sum("total_paisa"), discounts=Sum("discount_paisa"),
                              count=Count("pk"))
    result = Figures(invoiced=data["total"] or 0, discounts=data["discounts"] or 0,
                     invoice_count=data["count"] or 0)
    if business.slug == "ferry":
        verified = Payment.objects.filter(status=Payment.Status.VERIFIED,
                                          reviewed_at__gte=period.start_at,
                                          reviewed_at__lt=period.end_before)
        result.received_bkash = _sum(verified.filter(method=Payment.Method.BKASH))
        result.received_cash = _sum(verified.filter(method=Payment.Method.CASH))
        result.refunds = _sum(Refund.objects.filter(created_at__gte=period.start_at,
                                                    created_at__lt=period.end_before))
    else:
        receipts = BookingReceipt.objects.filter(
            invoice__business=business, voided_at__isnull=True,
            received_on__gte=period.start, received_on__lte=period.end)
        result.received_bkash = _sum(receipts.filter(method=BookingReceipt.Method.BKASH))
        result.received_cash = _sum(receipts.filter(method=BookingReceipt.Method.CASH))
        result.received_bank = _sum(receipts.filter(method=BookingReceipt.Method.BANK))
    expenses = Expense.objects.filter(business=business, spent_on__gte=period.start,
                                      spent_on__lte=period.end)
    result.expenses = _sum(expenses)
    result.expenses_by_category = {
        row["category"]: row["total"]
        for row in expenses.values("category").annotate(total=Sum("amount_paisa"))}
    return result


def outstanding(business: Business) -> Outstanding:
    result = Outstanding()
    if business.slug == "ferry":
        open_orders = FerryOrder.objects.filter(status=FerryOrder.Status.PLACED)
        for obligation in (Obligation.objects.filter(order__in=open_orders,
                                                     status=Obligation.Status.OPEN)
                           .prefetch_related("allocations__payment")):
            remaining = obligation.amount_paisa - sum(
                a.amount_paisa for a in obligation.allocations.all()
                if a.payment.status == Payment.Status.VERIFIED)
            if remaining <= 0:
                continue
            if obligation.kind == Obligation.Kind.COD:
                result.cod_to_collect += remaining
            else:
                result.other_due += remaining
        pending = Payment.objects.filter(order__in=open_orders, status=Payment.Status.PENDING)
        result.cash_to_reconcile = _sum(pending.filter(method=Payment.Method.CASH))
        result.cod_to_collect = max(result.cod_to_collect - result.cash_to_reconcile, 0)
        result.payments_to_check = _sum(pending.filter(method=Payment.Method.BKASH))
    else:
        invoices = (Invoice.objects.filter(business=business, status=Invoice.Status.ISSUED)
                    .annotate(received=Sum("receipts__amount_paisa",
                                           filter=Q(receipts__voided_at__isnull=True))))
        for invoice in invoices:
            result.other_due += max(invoice.total_paisa - (invoice.received or 0), 0)
    return result


def monthly(business: Business, period: Period) -> list[tuple[date, Figures]]:
    """The same figures month by month (the first and last month cut to the period)."""
    rows = []
    for first in period.months:
        last = date(first.year + first.month // 12, first.month % 12 + 1, 1) - timedelta(days=1)
        part = Period(max(first, period.start), min(last, period.end))
        rows.append((first, figures(business, part)))
    return rows


def activity(business: Business, period: Period) -> dict:
    reviews = Review.objects.published().filter(business=business,
                                                published_at__gte=period.start_at,
                                                published_at__lt=period.end_before)
    return {"reviews": reviews.summary()}


def report(period: Period, brand: str = "") -> dict:
    businesses = list(Business.objects.filter(slug__in=[brand] if brand
                                              else ["touchup", "ferry"]).order_by("pk"))
    brands = []
    total, total_due = Figures(), Outstanding()
    for business in businesses:
        f, o = figures(business, period), outstanding(business)
        brands.append({"business": business, "figures": f, "outstanding": o,
                       "monthly": monthly(business, period),
                       "activity": activity(business, period)})
        total = total.add(f)
        for name in ("cod_to_collect", "cash_to_reconcile", "other_due", "payments_to_check"):
            setattr(total_due, name, getattr(total_due, name) + getattr(o, name))
    return {"brands": brands, "total": total, "total_outstanding": total_due,
            "period": period}
