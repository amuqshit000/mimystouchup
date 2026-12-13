"""Automated accessibility audit of every kind of page, in both languages.

Checks the structural WCAG basics a parser can verify: page language, one h1 and no skipped
heading levels, alt text, labelled form controls, named links and buttons, unique ids and valid
ARIA references, plus colour contrast of both brand palettes. Keyboard and screen-reader
behaviour is still checked by hand in the browser.
"""

import re
from html.parser import HTMLParser
from pathlib import Path

import pytest
from django.conf import settings
from django.urls import reverse
from django.utils import translation

from apps.beauty.booking import confirm_appointment
from apps.billing.models import Invoice
from apps.billing.quotes import accept_quote, issue_quote
from apps.billing.tests.conftest import make_enquiry, quote_input

pytestmark = pytest.mark.django_db

CONTROLS = {"input", "select", "textarea"}
UNLABELLED_INPUT_TYPES = {"hidden", "submit", "button", "reset", "image"}


class Audit(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.problems: list[str] = []
        self.lang = None
        self.headings: list[int] = []
        self.ids: dict[str, int] = {}
        self.label_for: set[str] = set()
        self.refs: list[tuple[str, str]] = []
        self.controls: list[tuple[str, dict, bool]] = []  # (tag, attrs, inside_label)
        self.label_depth = 0
        self.open: list[dict] = []  # link/button/summary being collected
        self.in_template = 0

    # -- parsing ---------------------------------------------------------------------------
    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "template":
            self.in_template += 1
        if "id" in a:
            self.ids[a["id"]] = self.ids.get(a["id"], 0) + 1
        for attr in ("aria-labelledby", "aria-describedby", "aria-controls"):
            for ref in a.get(attr, "").split():
                self.refs.append((attr, ref))
        if re.fullmatch(r"h[1-6]", tag) and "sr-only" not in a.get("class", ""):
            self.headings.append(int(tag[1]))
        elif re.fullmatch(r"h[1-6]", tag):
            self.headings.append(int(tag[1]))
        if tag == "img" and "alt" not in a:
            self.problems.append(f"img without alt: {a.get('src', '')[:60]}")
        if tag == "label":
            self.label_depth += 1
            if a.get("for"):
                self.label_for.add(a["for"])
        if tag in CONTROLS and a.get("type", "text") not in UNLABELLED_INPUT_TYPES:
            self.controls.append((tag, a, self.label_depth > 0))
        if tag in ("a", "button", "summary") and not (tag == "a" and "href" not in a):
            self.open.append({"tag": tag, "attrs": a, "text": ""})
        if tag == "img" and self.open:
            self.open[-1]["text"] += a.get("alt", "")

    def handle_endtag(self, tag):
        if tag == "label":
            self.label_depth -= 1
        if tag == "template":
            self.in_template -= 1
        if self.open and self.open[-1]["tag"] == tag:
            item = self.open.pop()
            name = (item["text"].strip() or item["attrs"].get("aria-label", "")
                    or item["attrs"].get("aria-labelledby", "")
                    or item["attrs"].get("title", ""))
            if not name:
                self.problems.append(f"{tag} without an accessible name: {item['attrs']}")
            if self.open:
                self.open[-1]["text"] += item["text"]

    def handle_data(self, data):
        if self.open:
            self.open[-1]["text"] += data

    # -- verdict ---------------------------------------------------------------------------
    def check(self) -> list[str]:
        problems = list(self.problems)
        if self.lang not in ("en", "bn"):
            problems.append(f"html lang is {self.lang!r}")
        if self.headings.count(1) != 1:
            problems.append(f"expected one h1, found {self.headings.count(1)}")
        for prev, cur in zip(self.headings, self.headings[1:], strict=False):
            if cur > prev + 1:
                problems.append(f"heading level jumps from h{prev} to h{cur}")
        problems += [f"duplicate id {i!r}" for i, n in self.ids.items() if n > 1]
        problems += [f"{attr} points to missing id {ref!r}" for attr, ref in self.refs
                     if ref not in self.ids]
        for tag, a, wrapped in self.controls:
            if not (wrapped or a.get("id") in self.label_for or a.get("aria-label")
                    or a.get("aria-labelledby") or a.get("title")):
                problems.append(f"{tag} {a.get('name')!r} has no label")
        return problems


def audit(html: str) -> list[str]:
    parser = Audit()
    parser.feed(html)
    return parser.check()


def get(client, path):
    response = client.get(path)
    assert response.status_code == 200, (path, response.status_code)
    return response.text


def urls(lang, names):
    with translation.override(lang):
        return [reverse(name, args=args) for name, args in names]


PUBLIC = [("core:home", []), ("core:about", []), ("core:contact", []),
          ("beauty:service_list", []), ("beauty:service_detail", ["bridal-makeup"]),
          ("beauty:portfolio", []), ("beauty:availability", []), ("beauty:enquiry", []),
          ("ferry:landing", []), ("ferry:product_detail", ["silk-saree"]), ("ferry:cart", []),
          ("account_login", []), ("account_signup", []), ("account_reset_password", [])]


@pytest.mark.parametrize("lang", ["en", "bn"])
def test_public_pages(client, site_content, lang):
    failures = {path: audit(get(client, path)) for path in urls(lang, PUBLIC)}
    assert {p: f for p, f in failures.items() if f} == {}


@pytest.fixture
def booked(customer, manager, site_content, today):
    from datetime import timedelta

    day = today + timedelta(days=20)
    request = make_enquiry(customer, site_content, day, location="travel")
    issue_quote(reference=request.reference, staff=manager,
                data=quote_input(site_content, day, travel=150_000))
    other = make_enquiry(customer, site_content, day + timedelta(days=1))
    issue_quote(reference=other.reference, staff=manager,
                data=quote_input(site_content, day + timedelta(days=1)))
    accept_quote(reference=request.reference, customer=customer, revision=1)
    confirm_appointment(reference=request.reference, staff=manager)
    return request, other, Invoice.objects.get()


@pytest.mark.parametrize("lang", ["en", "bn"])
def test_customer_pages(client, customer, booked, lang):
    request, quoted, invoice = booked
    client.force_login(customer)
    pages = urls(lang, [("account:overview", []), ("account:enquiries", []),
                        ("account:messages", []), ("account:invoices", []),
                        ("account:request_detail", [request.reference]),
                        ("account:request_detail", [quoted.reference]),
                        ("account:thread", [request.reference]),
                        ("account:invoice_detail", [invoice.reference])])
    failures = {path: audit(get(client, path)) for path in pages}
    assert {p: f for p, f in failures.items() if f} == {}


@pytest.mark.parametrize("lang", ["en", "bn"])
def test_staff_pages(client, owner, booked, lang):
    request, quoted, invoice = booked
    client.force_login(owner)
    client.cookies["mt_language"] = lang
    pages = [reverse("dashboard:overview"), reverse("dashboard:inbox"),
             reverse("dashboard:request_detail", args=[request.reference]),
             reverse("dashboard:request_detail", args=[quoted.reference]),
             reverse("dashboard:quote_form", args=[quoted.reference]),
             reverse("dashboard:calendar"), reverse("dashboard:invoices"),
             reverse("dashboard:invoice_detail", args=[invoice.reference]),
             reverse("dashboard:moderation"), reverse("dashboard:roles")]
    failures = {path: audit(get(client, path)) for path in pages}
    assert {p: f for p, f in failures.items() if f} == {}


def test_forms_with_errors_stay_accessible(client, manager, booked):
    _request, quoted, _invoice = booked
    client.force_login(manager)
    page = client.post(reverse("dashboard:quote_form", args=[quoted.reference]), {}).text
    assert audit(page) == []
    assert 'aria-invalid="true"' in page and "data-autofocus" in page


def test_the_checker_catches_problems():
    bad = ('<html><body><h1>A</h1><h3>B</h3><img src="x"><input name="q">'
           '<a href="/x"></a><p id="d"></p><p id="d"></p>'
           '<button aria-describedby="nope">Go</button></body></html>')
    problems = audit(bad)
    assert len(problems) == 7, problems


# --- colour contrast ---------------------------------------------------------------------------

def _palette(brand: str) -> dict[str, str]:
    css = (Path(settings.BASE_DIR) / "assets" / "css" / "source.css").read_text(encoding="utf-8")
    pattern = r'\[data-brand="' + re.escape(brand) + r'"\]\s*\{(.*?)\}'
    block = re.search(pattern, css, re.S).group(1)
    return dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})", block))


def _luminance(hex_colour: str) -> float:
    channels = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a: str, b: str) -> float:
    la, lb = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


@pytest.mark.parametrize("brand", ["touchup", "ferry"])
@pytest.mark.parametrize(("fg", "bg"), [
    ("ink", "surface"), ("ink", "surface-2"), ("muted", "surface"), ("muted", "surface-2"),
    ("muted", "raised"), ("accent", "surface"), ("accent", "raised"), ("accent-ink", "accent"),
    ("accent-ink", "accent-strong"),
])
def test_text_colours_meet_wcag_aa(brand, fg, bg):
    colours = _palette(brand)
    assert contrast(colours[fg], colours[bg]) >= 4.5, (brand, fg, bg)
