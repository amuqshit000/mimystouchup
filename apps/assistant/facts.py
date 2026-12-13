"""Approved, public information the assistant may use: published services and starting prices,
listed Ferry products, delivery areas, policies and how booking and ordering work. Nothing from
customers' records is included."""

from dataclasses import dataclass, field

from apps.core.models import Business
from apps.core.money import PAISA_PER_TAKA


def _taka(paisa: int) -> int:
    return paisa // PAISA_PER_TAKA


@dataclass
class Facts:
    text: str
    amounts: set[int] = field(default_factory=set)  # every taka amount the text states


def _line(*parts) -> str:
    return " | ".join(p for p in parts if p)


def touchup_facts(business: Business | None) -> tuple[list[str], set[int]]:
    from apps.beauty.models import Service, TravelArea

    lines, amounts = ["# Mimy's Touchup (bridal makeup, henna and hairstyling)"], set()
    if business:
        lines.append(_line(f"Studio: {business.address_en}", business.address_bn,
                           business.opening_hours_en and f"Hours: {business.opening_hours_en}"))
    lines.append("## Services (starting prices; Mimy confirms the final price in a quote)")
    for service in Service.objects.published():
        price = _taka(service.starting_price_paisa)
        amounts.add(price)
        where = []
        if service.offers_studio:
            where.append("studio")
        if service.offers_travel:
            where.append("travels to the venue")
        lines.append(_line(f"- {service.name_en} / {service.name_bn}",
                           f"from ৳{price:,} per person",
                           f"about {service.typical_duration_minutes} min per person",
                           ", ".join(where), service.summary_en))
    areas = [f"{a.name_en} ({a.name_bn})" for a in TravelArea.objects.filter(is_active=True)]
    if areas:
        lines.append("Travel areas: " + ", ".join(areas) +
                     ". The travel charge is worked out for each venue and added to the quote.")
    lines.append(
        "How booking works: the customer sends an enquiry on the website (date, start time, "
        "ready-by time, services and number of people, studio or venue, photos). Mimy replies "
        "with a quote; the customer accepts it; then Mimy checks her calendar and confirms. "
        "No deposit is needed. The website's availability page shows open dates.")
    return lines, amounts


def ferry_facts(business: Business | None) -> tuple[list[str], set[int]]:
    from apps.ferry.models import DeliveryZone, Product

    lines, amounts = ["# Ferry (boutique: sarees, kurtis and women's outfits)"], set()
    for product in Product.objects.listed().prefetch_related("option_groups__values"):
        price = _taka(product.base_price_paisa)
        amounts.add(price)
        options = []
        for group in product.option_groups.all():
            values = []
            for value in group.values.all():
                if not value.is_available:
                    continue
                delta = _taka(value.price_delta_paisa)
                if delta:
                    amounts.update({delta, price + delta})
                values.append(f"{value.label_en}" + (f" (+৳{delta:,})" if delta else ""))
            options.append(f"{group.name_en}: {', '.join(values)}")
        lines.append(_line(
            f"- {product.name_en} / {product.name_bn}",
            f"{'from ' if product.price_is_starting else ''}৳{price:,}",
            product.get_availability_display(), product.lead_time_en,
            "; ".join(options), product.requires_measurements and "made to measure",
            product.summary_en))
    zones = []
    for zone in DeliveryZone.objects.filter(is_active=True):
        fee = _taka(zone.fee_paisa)
        amounts.add(fee)
        zones.append(f"{zone.name_en} ({zone.name_bn}) ৳{fee:,}")
    if zones:
        lines.append("Delivery fees: " + ", ".join(zones) + ".")
    percent = business.cod_advance_percent if business else 30
    lines.append(
        f"Payment: bKash in full before packing, or cash on delivery with {percent}% of the "
        "item price plus the delivery fee paid upfront by bKash. Made-to-measure pieces get a "
        "quote with the final price, advance and timing. Customers only ever share the bKash "
        "transaction ID, never a PIN or code.")
    lines.append(
        "How ordering works: add items to the cart on the website, choose the delivery area, "
        "then check out, or ask for a quote for made-to-measure items. Measurements are entered "
        "privately on the website.")
    if business and business.policy_paragraphs():
        lines.append("Return, exchange and cancellation policy: "
                     + " ".join(business.policy_paragraphs()))
    return lines, amounts


def build_facts(brand: str) -> Facts:
    """Facts for one brand (the thread's), with a pointer to the other one."""
    touchup, ferry = Business.touchup(), Business.ferry()
    if brand == Business.Slug.FERRY:
        lines, amounts = ferry_facts(ferry)
        lines.append("Mimy also runs Mimy's Touchup for bridal makeup, henna and hairstyling.")
    else:
        lines, amounts = touchup_facts(touchup)
        lines.append("Mimy also runs Ferry, a boutique for sarees, kurtis and outfits.")
    return Facts(text="\n".join(lines)[:6000], amounts=amounts)
