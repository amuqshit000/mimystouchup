"""Deterministic checks around the model: what language the customer writes in, what must never
reach the model, when a person must answer, and whether a drafted reply is safe to post."""

import re
from dataclasses import dataclass

BANGLA = re.compile(r"[ঀ-৿]")
LATIN = re.compile(r"[A-Za-z]")

# Common Banglish (Bangla in Latin letters) words. Two or more mark a Banglish message.
BANGLISH_WORDS = {
    "ami", "amar", "apni", "apnar", "apu", "vai", "bhai", "koto", "dam", "kemon", "ache",
    "achhe", "nai", "nei", "chai", "korte", "korben", "hobe", "kobe", "kothay", "ki", "kí",
    "na", "valo", "bhalo", "din", "taka", "tk", "jabe", "parben", "pari", "korbo", "lagbe",
    "biye", "shari", "sharee", "mehedi", "kintu", "ekta", "duita", "jonno", "theke",
    "dite", "niye", "ase", "asen", "acha", "accha", "thik", "koren", "bolen", "pawa",
    "jay", "keno", "kivabe", "dekhte", "kore", "ta", "er",
}


def detect_language(text: str, default: str = "en") -> str:
    """"bn" (Bangla script), "banglish" (Bangla in Latin letters) or "en"."""
    bangla = len(BANGLA.findall(text))
    latin = len(LATIN.findall(text))
    if bangla and bangla >= latin * 0.5:
        return "bn"
    words = set(re.findall(r"[a-z]+", text.lower()))
    if len(words & BANGLISH_WORDS) >= 2:
        return "banglish"
    if latin:
        return "en"
    return default


# --- redaction: contact details, links and payment references never reach the model ---------

REDACTIONS = [
    (re.compile(r"\S+@\S+\.\S+"), "[email]"),
    (re.compile(r"https?://\S+|www\.\S+", re.I), "[link]"),
    (re.compile(r"(?:\+?88)?0?1[3-9]\d{2}[\s-]?\d{3}[\s-]?\d{3}\b"), "[phone]"),
    (re.compile(r"(?:\+?৮৮)?০?১[৩-৯][০-৯]{2}[\s-]?[০-৯]{3}[\s-]?[০-৯]{3}"), "[phone]"),
    # bKash transaction IDs: 8-12 characters mixing letters and digits.
    (re.compile(r"\b(?=[A-Z0-9]*\d)(?=[A-Z0-9]*[A-Z])[A-Z0-9]{8,12}\b"), "[reference]"),
    (re.compile(r"\b\d{9,}\b"), "[number]"),
]


def redact(text: str) -> str:
    for pattern, replacement in REDACTIONS:
        text = pattern.sub(replacement, text)
    return text


# --- messages a person must answer ------------------------------------------------------------

HANDOFF_PATTERNS = {
    "asked for a person": [
        r"\bmimy\b", r"\bmimi\b", "মিমি", r"\bhuman\b", r"real person", r"\ba person\b",
        r"\bmanush\b", "মানুষ", r"talk to (?:someone|you|her)", r"call me", r"\bphone kor",
        r"kotha bol", "কথা বল", r"\bowner\b", r"\bagent\b",
    ],
    "price negotiation": [
        r"discount", r"\bkom\b", r"\bkomano\b", r"kom (?:hobe|koren|korben|den)", "ছাড়",
        "কম দাম", "কমানো", "দাম কম", "কম হবে", "কম করা", "কমিয়ে", "কম রাখ",
        r"cheaper", r"less price", r"lower (?:the )?price",
        r"best price", r"last price", r"negotiat", r"bargain",
    ],
    "payment": [
        r"\b(?:i|we|have|already) (?:paid|sent (?:the )?(?:money|payment))",
        r"payment (?:done|sent|made)", r"\btrx", r"transaction id", r"pathai(?:si|chi)",
        r"pathiyechi", "টাকা পাঠি", "পেমেন্ট কর", "পরিশোধ কর",
    ],
    "complaint, refund or cancellation": [
        r"refund", r"cancel", r"complain", r"damaged?", r"broken", r"wrong (?:size|item)",
        r"(?:want|like) to (?:return|exchange)", "ফেরত দিতে চাই", "বাতিল", "অভিযোগ", "নষ্ট",
        "সমস্যা", r"\bproblem\b",
        r"\bkharap\b", r"\bbatil\b",
    ],
    # Only Mimy knows her calendar: dates go to her (the public availability page is a guide).
    "date availability": [
        r"\bfree\b", r"available on", r"availab\w* (?:on|for) (?:the )?\d", r"\bkhali\b",
        r"\bfaka\b", "খালি আছেন", "ফ্রি আছেন", "সময় আছে", r"which dates?", r"what dates?",
        r"kobe (?:ashben|asben|parben|somoy)",
    ],
    "confirmation request": [
        r"\bconfirm", "নিশ্চিত কর", r"book (?:me|it|kore|koren|korun)", r"booking koren",
    ],
}
HANDOFF_RES = {reason: re.compile("|".join(patterns), re.I)
               for reason, patterns in HANDOFF_PATTERNS.items()}


def handoff_reason(text: str) -> str:
    """Why a person must answer this message ('' if the assistant may try)."""
    for reason, pattern in HANDOFF_RES.items():
        if pattern.search(text):
            return reason
    return ""


# --- checking a drafted reply -------------------------------------------------------------------

BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
AMOUNT = re.compile(r"(?:৳|tk\.?|taka|টাকা|bdt)\s*([\d০-৯][\d০-৯,]*)"
                    r"|([\d০-৯][\d০-৯,]*)\s*(?:৳|tk\b|taka|টাকা|bdt)", re.I)
COMMITMENTS = re.compile(
    r"\b(?:i have|i've|we have|we've) (?:booked|confirmed|reserved)|is (?:now )?confirmed|"
    r"\byou(?:'re| are) booked|discount of|\bdiscounted\b|special price|"
    r"বুক করা হয়েছে|নিশ্চিত করা হয়েছে|ছাড় দে",
    re.I)
MAX_REPLY_CHARS = 1200


def amounts_in(text: str) -> set[int]:
    found = set()
    for match in AMOUNT.finditer(text):
        raw = (match.group(1) or match.group(2) or "").translate(BN_DIGITS).replace(",", "")
        if raw.isdigit():
            found.add(int(raw))
    return found


@dataclass(frozen=True)
class Check:
    ok: bool
    reason: str = ""


def check_reply(reply: str, *, allowed_amounts: set[int], language: str) -> Check:
    """A drafted reply is posted only if it passes every check."""
    text = reply.strip()
    if not text:
        return Check(False, "empty reply")
    if len(text) > MAX_REPLY_CHARS:
        return Check(False, "reply too long")
    if COMMITMENTS.search(text):
        return Check(False, "reply makes a commitment only staff can make")
    unknown = amounts_in(text) - allowed_amounts
    if unknown:
        return Check(False, f"reply mentions amounts not in the approved facts: {sorted(unknown)}")
    if re.search(r"https?://|www\.", text, re.I):
        return Check(False, "reply contains a link")
    written = detect_language(text, default=language)
    if language == "bn" and written != "bn":
        return Check(False, "reply isn't in Bangla")
    if language == "en" and written == "bn":
        return Check(False, "reply isn't in English")
    # Banglish customers may get Banglish or Bangla script: both read naturally.
    return Check(True)
