"""Money is stored as integer paisa (৳1 = 100 paisa). Never use floats for money."""

from decimal import ROUND_HALF_UP, Decimal

PAISA_PER_TAKA = 100
BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def taka_to_paisa(taka: int | str | Decimal) -> int:
    return int((Decimal(str(taka)) * PAISA_PER_TAKA).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def percent_of(amount_paisa: int, percent: int | Decimal) -> int:
    """Percentage of an amount, rounded half-up to the nearest paisa."""
    value = Decimal(amount_paisa) * Decimal(str(percent)) / Decimal(100)
    return int(value.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def _group_south_asian(digits: str) -> str:
    """1234567 -> 12,34,567 (lakh/crore grouping used in Bangladesh)."""
    if len(digits) <= 3:
        return digits
    head, tail = digits[:-3], digits[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return ",".join(groups) + "," + tail


def format_bdt(amount_paisa: int | None, language: str = "en") -> str:
    """Format paisa as taka: 200000 -> '৳2,000'; shows paisa only when present."""
    if amount_paisa is None:
        return ""
    sign = "-" if amount_paisa < 0 else ""
    taka, paisa = divmod(abs(int(amount_paisa)), PAISA_PER_TAKA)
    text = _group_south_asian(str(taka))
    if paisa:
        text += f".{paisa:02d}"
    text = f"{sign}৳{text}"
    if language == "bn":
        text = text.translate(BN_DIGITS)
    return text


def localize_digits(value, language: str = "en") -> str:
    text = str(value)
    return text.translate(BN_DIGITS) if language == "bn" else text
