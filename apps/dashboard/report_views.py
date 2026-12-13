"""Staff: money reports by brand and period, with a CSV download."""

import csv
from datetime import date, timedelta

from django import forms
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.accounts.permissions import staff_required
from apps.billing.forms import _date_input
from apps.core.money import PAISA_PER_TAKA
from apps.core.translation import translated
from apps.expenses.models import Expense

from .reports import Period, report
from .views import SECTIONS

PRESETS = [
    ("this_month", gettext_lazy("This month")),
    ("last_month", gettext_lazy("Last month")),
    ("this_year", gettext_lazy("This year")),
    ("last_year", gettext_lazy("Last year")),
    ("custom", gettext_lazy("Choose dates")),
]
MAX_DAYS = 3 * 366


class PeriodForm(forms.Form):
    period = forms.ChoiceField(choices=PRESETS, required=False)
    start = forms.DateField(label=gettext_lazy("From"), required=False, widget=_date_input())
    end = forms.DateField(label=gettext_lazy("To"), required=False, widget=_date_input())
    brand = forms.ChoiceField(required=False, choices=[
        ("", gettext_lazy("Both businesses")), ("touchup", gettext_lazy("Mimy's Touchup")),
        ("ferry", "Ferry")])

    def period_value(self) -> Period:
        today = timezone.localdate()
        data = self.cleaned_data if self.is_bound and self.is_valid() else {}
        preset = data.get("period") or "this_month"
        first = today.replace(day=1)
        if preset == "last_month":
            end = first - timedelta(days=1)
            return Period(end.replace(day=1), end)
        if preset == "this_year":
            return Period(date(today.year, 1, 1), today)
        if preset == "last_year":
            return Period(date(today.year - 1, 1, 1), date(today.year - 1, 12, 31))
        if preset == "custom" and data.get("start") and data.get("end"):
            start, end = sorted([data["start"], data["end"]])
            end = min(end, today)
            start = max(start, end - timedelta(days=MAX_DAYS))
            return Period(min(start, end), end)
        return Period(first, today)


@staff_required
def reports(request):
    form = PeriodForm(request.GET or None)
    period = form.period_value()
    brand = form.cleaned_data.get("brand", "") if form.is_bound and form.is_valid() else ""
    data = report(period, brand)
    if request.GET.get("format") == "csv":
        return _csv(data, f"report-{period.start}-{period.end}{'-' + brand if brand else ''}.csv")
    categories = dict(Expense.Category.choices)
    for row in data["brands"]:
        row["categories"] = sorted(
            ((categories.get(k, k), v) for k, v in row["figures"].expenses_by_category.items()),
            key=lambda item: -item[1])
    query = request.GET.copy()
    query["format"] = "csv"
    return render(request, "dashboard/reports.html", {
        "sections": SECTIONS, "form": form, "brand": brand, "csv_query": query.urlencode(),
        **data})


def _taka(paisa: int) -> str:
    return f"{paisa / PAISA_PER_TAKA:.2f}"


def _csv(data: dict, filename: str) -> HttpResponse:
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response.write("﻿")
    writer = csv.writer(response)
    writer.writerow([_("Business"), _("Month"), _("Invoiced (BDT)"), _("Discounts (BDT)"),
                     _("Received by bKash (BDT)"), _("Received in cash (BDT)"),
                     _("Received by bank or card (BDT)"), _("Refunds (BDT)"),
                     _("Expenses (BDT)"), _("Net cash (BDT)")])
    for row in data["brands"]:
        name = translated(row["business"], "name")
        for month, f in row["monthly"]:
            writer.writerow([name, month.strftime("%Y-%m"), _taka(f.invoiced),
                             _taka(f.discounts), _taka(f.received_bkash),
                             _taka(f.received_cash), _taka(f.received_bank),
                             _taka(f.refunds), _taka(f.expenses), _taka(f.net_cash)])
    return response
