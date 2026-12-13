"""Staff: record, correct and export business expenses."""

import csv
from datetime import date

from django.contrib import messages
from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.accounts.permissions import staff_required
from apps.audit.models import AuditEvent
from apps.core.money import PAISA_PER_TAKA
from apps.core.translation import translated
from apps.expenses.forms import ExpenseForm
from apps.expenses.models import Expense

from .views import SECTIONS


def parse_month(value: str) -> date:
    """'2026-11' -> date(2026, 11, 1); this month if missing or invalid."""
    try:
        year, month = (int(part) for part in value.split("-"))
        return date(year, month, 1)
    except (ValueError, AttributeError):
        today = timezone.localdate()
        return today.replace(day=1)


def next_month(first: date) -> date:
    return date(first.year + first.month // 12, first.month % 12 + 1, 1)


def previous_month(first: date) -> date:
    return date(first.year - (first.month == 1), (first.month - 2) % 12 + 1, 1)


def _filtered(request):
    month = parse_month(request.GET.get("month", ""))
    brand = request.GET.get("brand", "")
    expenses = Expense.objects.filter(spent_on__gte=month, spent_on__lt=next_month(month))
    if brand in ("touchup", "ferry"):
        expenses = expenses.filter(business__slug=brand)
    else:
        brand = ""
    return month, brand, expenses.select_related("business", "request", "created_by")


@staff_required
def expense_list(request):
    month, brand, expenses = _filtered(request)
    if request.GET.get("format") == "csv":
        return _csv(expenses, f"expenses-{month:%Y-%m}{'-' + brand if brand else ''}.csv")
    if request.method == "POST":
        form = ExpenseForm(request.POST)
        if form.is_valid():
            form.instance.created_by = request.user
            expense = form.save()
            AuditEvent.record(request, "expense.created", expense, before={},
                              after=expense.snapshot())
            messages.success(request, _("Expense saved."))
            return redirect(f"{request.path}?month={expense.spent_on:%Y-%m}"
                            + (f"&brand={brand}" if brand else ""))
    else:
        initial = {}
        if brand:
            from apps.core.models import Business

            initial["business"] = Business.objects.filter(slug=brand).first()
        form = ExpenseForm(initial=initial)
    labels = dict(Expense.Category.choices)
    by_category = [(labels.get(row["category"], row["category"]), row["total"])
                   for row in expenses.values("category").annotate(total=Sum("amount_paisa"))
                   .order_by("-total")]
    today = timezone.localdate()
    return render(request, "dashboard/expenses.html", {
        "sections": SECTIONS, "form": form, "expenses": list(expenses), "brand": brand,
        "month": month, "previous": previous_month(month),
        "next": next_month(month) if next_month(month) <= today else None,
        "total": expenses.aggregate(total=Sum("amount_paisa"))["total"] or 0,
        "by_category": by_category, "show_form": request.method == "POST",
    })


@staff_required
def expense_edit(request, pk):
    expense = get_object_or_404(Expense.objects.select_related("request"), pk=pk)
    before = expense.snapshot()
    if request.method == "POST":
        form = ExpenseForm(request.POST, instance=expense)
        if form.is_valid():
            form.save()
            AuditEvent.record(request, "expense.changed", expense, before=before,
                              after=expense.snapshot())
            messages.success(request, _("Expense updated."))
            return redirect(f"{_list_url()}?month={expense.spent_on:%Y-%m}")
    else:
        form = ExpenseForm(instance=expense)
    return render(request, "dashboard/expense_form.html", {
        "sections": SECTIONS, "form": form, "expense": expense})


@staff_required
@require_POST
def expense_delete(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    month = expense.spent_on
    AuditEvent.record(request, "expense.deleted", expense, before=expense.snapshot(), after={})
    expense.delete()
    messages.success(request, _("Expense deleted."))
    return redirect(f"{_list_url()}?month={month:%Y-%m}")


def _list_url() -> str:
    from django.urls import reverse

    return reverse("dashboard:expenses")


def _csv(expenses, filename: str) -> HttpResponse:
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response.write("﻿")  # so Excel opens Bangla text correctly
    writer = csv.writer(response)
    writer.writerow([_("Date"), _("Business"), _("Category"), _("Description"), _("Paid to"),
                     _("Paid by"), _("Amount (BDT)"), _("Booking or order")])
    for e in expenses.order_by("spent_on", "pk"):
        writer.writerow([e.spent_on.isoformat(), translated(e.business, "name"),
                         e.get_category_display(),
                         _safe(e.description), _safe(e.paid_to), e.get_method_display(),
                         f"{e.amount_paisa / PAISA_PER_TAKA:.2f}",
                         e.request.reference if e.request_id else ""])
    return response


def _safe(value: str) -> str:
    """Stop spreadsheet apps treating a cell as a formula."""
    return "'" + value if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value
