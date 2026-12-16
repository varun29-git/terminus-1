"""Indian date parsing.

Indian dates are DD/MM/YYYY, which is ambiguous with the US MM/DD/YYYY, and
they are written with month names in eight scripts. "१५ मार्च २०२६" is a
date; so is "15-3-26". Getting this wrong silently swaps day and month, which
is the kind of bug that ships for years.

The parser defaults to day-first (the Indian convention) and reports when a
numeric date is genuinely ambiguous rather than guessing silently.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass

from .numbers import to_ascii_digits

MONTHS: dict[str, int] = {}

_MONTH_TABLE = {
    1: ("january", "jan", "जनवरी", "जानेवारी", "জানুয়ারি", "ஜனவரி", "జనవరి", "ಜನವರಿ", "ജനുവരി", "જાન્યુઆરી"),
    2: ("february", "feb", "फ़रवरी", "फेब्रुवारी", "ফেব্রুয়ারি", "பிப்ரவரி", "ఫిబ్రవరి", "ಫೆಬ್ರವರಿ", "ഫെബ്രുവരി", "ફેબ્રુઆરી"),
    3: ("march", "mar", "मार्च", "মার্চ", "மார்ச்", "మార్చి", "ಮಾರ್ಚ್", "മാർച്ച്", "માર્ચ"),
    4: ("april", "apr", "अप्रैल", "एप्रिल", "এপ্রিল", "ஏப்ரல்", "ఏప్రిల్", "ಏಪ್ರಿಲ್", "ഏപ്രിൽ", "એપ્રિલ"),
    5: ("may", "मई", "मे", "মে", "மே", "మే", "ಮೇ", "മേയ്", "મે"),
    6: ("june", "jun", "जून", "জুন", "ஜூன்", "జూన్", "ಜೂನ್", "ജൂൺ", "જૂન"),
    7: ("july", "jul", "जुलाई", "जुलै", "জুলাই", "ஜூலை", "జూలై", "ಜುಲೈ", "ജൂലൈ", "જુલાઈ"),
    8: ("august", "aug", "अगस्त", "ऑगस्ट", "আগস্ট", "ஆகஸ்ட்", "ఆగస్టు", "ಆಗಸ್ಟ್", "ഓഗസ്റ്റ്", "ઓગસ્ટ"),
    9: ("september", "sep", "सितंबर", "सप्टेंबर", "সেপ্টেম্বর", "செப்டம்பர்", "సెప్టెంబర్", "ಸೆಪ್ಟೆಂಬರ್", "സെപ്റ്റംബർ", "સપ્ટેમ્બર"),
    10: ("october", "oct", "अक्टूबर", "ऑक्टोबर", "অক্টোবর", "அக்டோபர்", "అక్టోబర్", "ಅಕ್ಟೋಬರ್", "ഒക്ടോബർ", "ઓક્ટોબર"),
    11: ("november", "nov", "नवंबर", "नोव्हेंबर", "নভেম্বর", "நவம்பர்", "నవంబర్", "ನವೆಂಬರ್", "നവംബർ", "નવેમ્બર"),
    12: ("december", "dec", "दिसंबर", "डिसेंबर", "ডিসেম্বর", "டிசம்பர்", "డిసెంబర్", "ಡಿಸೆಂಬರ್", "ഡിസംബർ", "ડિસેમ્બર"),
}
for _num, _names in _MONTH_TABLE.items():
    for _n in _names:
        MONTHS[_n.lower()] = _num

RELATIVE = {
    "today": 0, "आज": 0, "আজ": 0, "இன்று": 0, "ఈరోజు": 0, "ಇಂದು": 0, "ഇന്ന്": 0, "આજે": 0,
    "tomorrow": 1, "कल": 1, "আগামীকাল": 1, "நாளை": 1, "రేపు": 1, "ನಾಳೆ": 1, "നാളെ": 1, "કાલે": 1,
    "yesterday": -1, "बीता कल": -1, "গতকাল": -1, "நேற்று": -1, "నిన్న": -1, "ನಿನ್ನೆ": -1, "ഇന്നലെ": -1, "ગઈકાલે": -1,
}

ISO_RE = re.compile(r"(?<!\d)(\d{4})-(\d{1,2})-(\d{1,2})(?!\d)")
NUMERIC_RE = re.compile(r"(?<!\d)(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4})(?!\d)")
# Month names contain combining marks (the virama in मार्च), which Python's
# \w excludes, so match any non-space non-digit run instead.
DMY_NAMED_RE = re.compile(r"(?<!\d)(\d{1,2})\s+([^\s\d.,]{1,20})\.?\s+(\d{4})(?!\d)", re.UNICODE)
MDY_NAMED_RE = re.compile(r"([^\s\d.,]{1,20})\.?\s+(\d{1,2}),?\s+(\d{4})", re.UNICODE)


@dataclass
class ParsedDate:
    iso: str | None = None
    day: int | None = None
    month: int | None = None
    year: int | None = None
    ambiguous: bool = False
    matched: str | None = None
    note: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def _expand_year(y: int) -> int:
    if y >= 100:
        return y
    # Two-digit years: 00-49 -> 2000s, 50-99 -> 1900s.
    return 2000 + y if y < 50 else 1900 + y


def _valid(d: int, m: int, y: int) -> bool:
    if not (1 <= m <= 12 and 1 <= d <= 31 and 1900 <= y <= 2200):
        return False
    days = [31, 29 if (y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)) else 28,
            31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    return d <= days[m - 1]


def parse(text: str) -> ParsedDate:
    """Parse the first date in a string. Day-first, Indian convention."""
    work = to_ascii_digits(text)

    m = ISO_RE.search(work)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if _valid(d, mo, y):
            return ParsedDate(f"{y:04d}-{mo:02d}-{d:02d}", d, mo, y, False, m.group(0))

    m = DMY_NAMED_RE.search(work)
    if m:
        d, name, y = int(m.group(1)), m.group(2).lower(), int(m.group(3))
        mo = MONTHS.get(name)
        if mo and _valid(d, mo, y):
            return ParsedDate(f"{y:04d}-{mo:02d}-{d:02d}", d, mo, y, False, m.group(0))

    m = MDY_NAMED_RE.search(work)
    if m:
        name, d, y = m.group(1).lower(), int(m.group(2)), int(m.group(3))
        mo = MONTHS.get(name)
        if mo and _valid(d, mo, y):
            return ParsedDate(f"{y:04d}-{mo:02d}-{d:02d}", d, mo, y, False, m.group(0))

    m = NUMERIC_RE.search(work)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), _expand_year(int(m.group(3)))
        # Day-first is the Indian convention. If only the month-first reading
        # is valid, use it; if both are valid, flag the ambiguity.
        dmy_ok = _valid(a, b, y)
        mdy_ok = _valid(b, a, y)
        if dmy_ok and not mdy_ok:
            return ParsedDate(f"{y:04d}-{b:02d}-{a:02d}", a, b, y, False, m.group(0))
        if mdy_ok and not dmy_ok:
            return ParsedDate(f"{y:04d}-{a:02d}-{b:02d}", b, a, y, False, m.group(0),
                              "read as month-first because day-first is not a valid date")
        if dmy_ok and mdy_ok:
            return ParsedDate(f"{y:04d}-{b:02d}-{a:02d}", a, b, y, True, m.group(0),
                              "ambiguous: read as day-first (Indian convention); "
                              "month-first would also be valid")

    lowered = work.lower()
    for word, delta in RELATIVE.items():
        if re.search(rf"\b{re.escape(word)}\b", lowered):
            return ParsedDate(None, None, None, None, False, word,
                              f"relative date: {delta:+d} day(s) from today")

    return ParsedDate(note="no date found")


def to_indian(iso: str) -> str:
    """Render an ISO date the Indian way: 2026-03-15 -> 15/03/2026."""
    y, m, d = iso.split("-")
    return f"{d}/{m}/{y}"
