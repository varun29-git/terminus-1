"""Indic numerals and Indian number formatting.

Two things every Indian product needs and almost no library gets right:

1. **Indic digits.** Aadhaar numbers, phone numbers and amounts are routinely
   written in Devanagari, Bengali, Tamil and other scripts. Any pattern match
   has to normalise them first.

2. **Lakh/crore grouping.** India groups digits as 1,00,000 and 1,00,00,000,
   not 100,000 and 10,000,000. Western grouping is wrong here and reads as a
   bug to an Indian user.
"""
from __future__ import annotations

# Unicode digit blocks, one per script. Each block is ten consecutive
# codepoints starting at the script's zero.
DIGIT_ZEROS: dict[str, int] = {
    "devanagari": 0x0966,
    "bengali": 0x09E6,
    "gurmukhi": 0x0A66,
    "gujarati": 0x0AE6,
    "oriya": 0x0B66,
    "tamil": 0x0BE6,
    "telugu": 0x0C66,
    "kannada": 0x0CE6,
    "malayalam": 0x0D66,
}

# Reverse lookup: codepoint -> ASCII digit.
_INDIC_TO_ASCII: dict[str, str] = {}
for _zero in DIGIT_ZEROS.values():
    for _i in range(10):
        _INDIC_TO_ASCII[chr(_zero + _i)] = str(_i)


def to_ascii_digits(text: str) -> str:
    """Convert every Indic digit in the string to its ASCII equivalent.

    Length-preserving, so character offsets stay valid for reporting.
    """
    return "".join(_INDIC_TO_ASCII.get(ch, ch) for ch in text)


def to_indic_digits(text: str, script: str = "devanagari") -> str:
    """Convert ASCII digits to the given script's digits."""
    if script not in DIGIT_ZEROS:
        raise ValueError(f"unknown script {script!r}; choose from {sorted(DIGIT_ZEROS)}")
    zero = DIGIT_ZEROS[script]
    return "".join(chr(zero + int(ch)) if ch.isascii() and ch.isdigit() else ch for ch in text)


def has_indic_digits(text: str) -> bool:
    return any(ch in _INDIC_TO_ASCII for ch in text)


def format_indian(value: int | float | str, decimals: int = 0) -> str:
    """Format a number with Indian digit grouping.

    100000 -> 1,00,000
    10000000 -> 1,00,00,000
    1234567.5 -> 12,34,567.5
    """
    if isinstance(value, str):
        value = float(value.replace(",", ""))
    negative = value < 0
    value = abs(value)

    if decimals:
        whole, _, frac = f"{value:.{decimals}f}".partition(".")
    else:
        whole, frac = str(int(round(value))), ""

    # Last three digits form the first group; everything above groups in twos.
    if len(whole) <= 3:
        grouped = whole
    else:
        head, tail = whole[:-3], whole[-3:]
        parts: list[str] = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        grouped = ",".join(parts + [tail])

    out = grouped + (f".{frac}" if frac else "")
    return f"-{out}" if negative else out


def parse_indian(text: str) -> float:
    """Parse an Indian-grouped number back to a float."""
    cleaned = to_ascii_digits(text).replace(",", "").replace("₹", "").strip()
    return float(cleaned)


def format_currency(value: int | float, symbol: str = "₹", decimals: int = 0) -> str:
    """Format an amount as Indian currency: ₹1,00,000."""
    return f"{symbol}{format_indian(value, decimals)}"


def _trim(n: float) -> str:
    return f"{n:.2f}".rstrip("0").rstrip(".")


def spell_indian(value: int) -> str:
    """Render a number the way it is spoken in Indian English.

    100000 -> "1 lakh", 2500000 -> "25 lakh", 10000000 -> "1 crore"
    """
    if value >= 10_000_000:
        return f"{_trim(value / 10_000_000)} crore"
    if value >= 100_000:
        return f"{_trim(value / 100_000)} lakh"
    if value >= 1_000:
        return f"{_trim(value / 1_000)} thousand"
    return str(value)
