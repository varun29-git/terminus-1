"""Indian currency, phone and vehicle identifiers.

Three things every Indian product parses and most get subtly wrong:

- **Currency** is written "₹1.5 लाख" as often as "150000". The multiplier
  words differ across eight scripts.
- **Phone numbers** arrive with +91, 0, spaces, hyphens, or all three.
- **Vehicle registrations** encode state, RTO, series and number, and the
  newer BH (Bharat) series has a different shape entirely.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass

from .numbers import to_ascii_digits

# ---------------------------------------------------------------------------
# Currency
# ---------------------------------------------------------------------------

CURRENCY_SYMBOLS = ("₹", "rs.", "rs", "inr", "रु", "৳", "₹", "ரூ", "రూ", "ರೂ", "രൂ", "રૂ")

MULTIPLIERS: dict[str, int] = {
    "crore": 10_000_000, "crores": 10_000_000, "cr": 10_000_000,
    "करोड़": 10_000_000, "কোটি": 10_000_000, "கோடி": 10_000_000,
    "కోటి": 10_000_000, "ಕೋಟಿ": 10_000_000, "കോടി": 10_000_000, "કરોડ": 10_000_000,
    "lakh": 100_000, "lakhs": 100_000, "lac": 100_000, "lacs": 100_000,
    "लाख": 100_000, "লাখ": 100_000, "லட்சம்": 100_000, "లక్ష": 100_000,
    "ಲಕ್ಷ": 100_000, "ലക്ഷം": 100_000, "લાખ": 100_000,
    "thousand": 1_000, "k": 1_000,
    "हज़ार": 1_000, "हजार": 1_000, "হাজার": 1_000, "ஆயிரம்": 1_000,
    "వేయి": 1_000, "ಸಾವಿರ": 1_000, "ആയിരം": 1_000, "હજાર": 1_000,
}

CURRENCY_RE = re.compile(
    r"(?:₹|rs\.?|inr|रु|৳|ரூ|రూ|ರೂ|രൂ|રૂ)?\s*"
    r"(\d[\d,]*(?:\.\d+)?)\s*"
    r"(crores?|cr|lakhs?|lacs?|thousand|k|करोड़|कोटि|কোটি|கோடி|కోటి|ಕೋಟಿ|കോടി|કરોડ|"
    r"लाख|লাখ|லட்சம்|లక్ష|ಲಕ್ಷ|ലക്ഷം|લાખ|हज़ार|हजार|হাজার|ஆயிரம்|వేయి|ಸಾವಿರ|ആയിരം|હજાર)?",
    re.IGNORECASE,
)


@dataclass
class Money:
    amount: float | None = None
    currency: str = "INR"
    matched: str | None = None
    note: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def parse_currency(text: str) -> Money:
    """Parse an Indian money expression into a number.

    "₹1.5 लाख" -> 150000.0, "2 crore" -> 20000000.0, "Rs 45,000" -> 45000.0
    """
    work = to_ascii_digits(text)
    for m in CURRENCY_RE.finditer(work):
        raw = m.group(1)
        if not raw:
            continue
        try:
            value = float(raw.replace(",", ""))
        except ValueError:
            continue
        word = (m.group(2) or "").lower()
        mult = MULTIPLIERS.get(word, 1)
        return Money(value * mult, "INR", m.group(0).strip())
    return Money(note="no amount found")


# ---------------------------------------------------------------------------
# Phone
# ---------------------------------------------------------------------------

PHONE_RE = re.compile(r"(?<!\d)(?:\+?91[\s-]?|0)?([6-9](?:[\s-]?\d){9})(?!\d)")


@dataclass
class Phone:
    e164: str | None = None
    national: str | None = None
    valid: bool = False
    matched: str | None = None
    note: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def normalize_phone(text: str) -> Phone:
    """Normalise an Indian mobile number to E.164 (+91XXXXXXXXXX)."""
    work = to_ascii_digits(text)
    m = PHONE_RE.search(work)
    if not m:
        return Phone(note="no Indian mobile number found")
    digits = re.sub(r"\D", "", m.group(1))
    if len(digits) != 10 or digits[0] not in "6789":
        return Phone(note=f"not a valid Indian mobile: {digits}")
    return Phone(f"+91{digits}", digits, True, m.group(0).strip())


# ---------------------------------------------------------------------------
# Vehicle registration
# ---------------------------------------------------------------------------

STATE_CODES = {
    "AP": "Andhra Pradesh", "AR": "Arunachal Pradesh", "AS": "Assam", "BR": "Bihar",
    "CG": "Chhattisgarh", "GA": "Goa", "GJ": "Gujarat", "HR": "Haryana",
    "HP": "Himachal Pradesh", "JH": "Jharkhand", "KA": "Karnataka", "KL": "Kerala",
    "MP": "Madhya Pradesh", "MH": "Maharashtra", "MN": "Manipur", "ML": "Meghalaya",
    "MZ": "Mizoram", "NL": "Nagaland", "OD": "Odisha", "PB": "Punjab",
    "RJ": "Rajasthan", "SK": "Sikkim", "TN": "Tamil Nadu", "TS": "Telangana",
    "TR": "Tripura", "UP": "Uttar Pradesh", "UK": "Uttarakhand", "WB": "West Bengal",
    "AN": "Andaman and Nicobar", "CH": "Chandigarh", "DD": "Daman and Diu",
    "DL": "Delhi", "DN": "Dadra and Nagar Haveli", "JK": "Jammu and Kashmir",
    "LA": "Ladakh", "LD": "Lakshadweep", "PY": "Puducherry",
}

BH_RE = re.compile(r"(?<![A-Z0-9])(\d{2})\s?BH\s?(\d{4})\s?([A-Z]{1,2})(?![A-Z0-9])")
# Delhi and some states write the series across two groups: DL 3C AB 1234.
STD_RE = re.compile(r"(?<![A-Z0-9])([A-Z]{2})[\s-]?(\d{1,2})[\s-]?([A-Z]{1,3}(?:\s[A-Z]{1,2})?)[\s-]?(\d{4})(?![A-Z0-9])")


@dataclass
class Vehicle:
    raw: str | None = None
    state_code: str | None = None
    state: str | None = None
    rto: str | None = None
    series: str | None = None
    number: str | None = None
    kind: str | None = None
    valid: bool = False
    note: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def parse_vehicle(text: str) -> Vehicle:
    """Parse an Indian vehicle registration.

    MH12AB1234 -> state MH (Maharashtra), RTO 12, series AB, number 1234.
    21BH1234AB -> Bharat series, year 2021.
    """
    work = to_ascii_digits(text).upper()

    m = BH_RE.search(work)
    if m:
        return Vehicle(m.group(0), None, None, None, m.group(3), m.group(2),
                       "bharat", True, f"Bharat series, year 20{m.group(1)}")

    m = STD_RE.search(work)
    if m:
        code = m.group(1)
        state = STATE_CODES.get(code)
        return Vehicle(
            m.group(0), code, state, m.group(2), m.group(3), m.group(4),
            "standard", state is not None,
            None if state else f"unknown state code {code}",
        )

    return Vehicle(note="no vehicle registration found")
