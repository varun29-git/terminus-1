"""Indian PII detection and redaction.

India's DPDP Act 2023 makes detecting and redacting personal data a legal
requirement, and Indian identifiers are written in Indic scripts as often as
in Latin. An Aadhaar number typed as १२३४ ५६७८ ९०१२ is still an Aadhaar
number; almost no tool catches it.

The approach: normalise Indic digits to ASCII (length-preserving, so offsets
stay valid), then match. Aadhaar is additionally checked with its Verhoeff
checksum, which removes almost all false positives from random 12-digit runs.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass

from .numbers import to_ascii_digits

# ---------------------------------------------------------------------------
# Verhoeff checksum (used by Aadhaar)
# ---------------------------------------------------------------------------

_D = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
    [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
    [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
    [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
    [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
    [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
    [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
    [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
    [9, 8, 7, 6, 5, 4, 3, 2, 1, 0],
]
_P = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
    [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
    [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
    [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
    [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
    [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
    [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
]


def verhoeff_valid(number: str) -> bool:
    """True when the digit string passes the Verhoeff checksum."""
    digits = [int(c) for c in number if c.isdigit()]
    if not digits:
        return False
    c = 0
    for i, digit in enumerate(reversed(digits)):
        c = _D[c][_P[i % 8][digit]]
    return c == 0


def luhn_valid(number: str) -> bool:
    digits = [int(c) for c in number if c.isdigit()]
    if len(digits) < 12:
        return False
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


# ---------------------------------------------------------------------------
# Patterns
# ---------------------------------------------------------------------------

@dataclass
class Match:
    type: str
    value: str
    start: int
    end: int
    valid: bool = True

    def to_dict(self) -> dict:
        return asdict(self)


# (name, compiled regex, validator or None)
PATTERNS: list[tuple[str, re.Pattern, object]] = [
    ("aadhaar", re.compile(r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)"), verhoeff_valid),
    ("pan", re.compile(r"(?<![A-Z0-9])[A-Z]{5}\d{4}[A-Z](?![A-Z0-9])"), None),
    ("gstin", re.compile(r"(?<![A-Z0-9])\d{2}[A-Z]{5}\d{4}[A-Z][0-9A-Z]{3}(?![A-Z0-9])"), None),
    ("ifsc", re.compile(r"(?<![A-Z0-9])[A-Z]{4}0[A-Z0-9]{6}(?![A-Z0-9])"), None),
    ("upi", re.compile(r"(?<![\w.+-])[\w.+-]{2,}@[a-zA-Z]{2,}(?![\w.])"), None),
    ("email", re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+\.[\w.]{2,}"), None),
    ("phone", re.compile(r"(?<!\d)(?:\+91[\s-]?|0)?[6-9](?:[\s-]?\d){9}(?!\d)"), None),
    ("vehicle", re.compile(r"(?<![A-Z0-9])[A-Z]{2}[\s-]?\d{1,2}[\s-]?[A-Z]{1,3}[\s-]?\d{4}(?![A-Z0-9])"), None),
    ("card", re.compile(r"(?<!\d)(?:\d[ -]?){15,18}\d(?!\d)"), luhn_valid),
]

# Types that are only meaningful when the checksum passes.
CHECKSUM_REQUIRED = {"aadhaar", "card"}


def detect(text: str, types: list[str] | None = None) -> list[Match]:
    """Find Indian PII in a string, including Indic-script digits.

    Overlapping matches are resolved longest-first, so an Aadhaar number is
    not also reported as a phone number.
    """
    normalised = to_ascii_digits(text)
    wanted = set(types) if types else None
    found: list[Match] = []

    for name, pattern, validator in PATTERNS:
        if wanted and name not in wanted:
            continue
        for m in pattern.finditer(normalised):
            value = text[m.start():m.end()]
            ok = True
            if validator is not None:
                ok = bool(validator(m.group(0)))
            if name in CHECKSUM_REQUIRED and not ok:
                continue
            found.append(Match(name, value, m.start(), m.end(), ok))

    # Longest match wins on overlap.
    found.sort(key=lambda x: (x.start, -(x.end - x.start)))
    kept: list[Match] = []
    for cand in found:
        if any(cand.start < k.end and k.start < cand.end for k in kept):
            continue
        kept.append(cand)
    kept.sort(key=lambda x: x.start)
    return kept


def redact(text: str, mask: str = "[REDACTED]", types: list[str] | None = None) -> tuple[str, list[Match]]:
    """Replace detected PII with a mask. Returns (redacted_text, matches)."""
    matches = detect(text, types)
    if not matches:
        return text, []
    out: list[str] = []
    cursor = 0
    for m in matches:
        out.append(text[cursor:m.start])
        out.append(f"[{m.type.upper()}]" if mask == "[REDACTED]" else mask)
        cursor = m.end
    out.append(text[cursor:])
    return "".join(out), matches


def summarize(matches: list[Match]) -> dict:
    counts: dict[str, int] = {}
    for m in matches:
        counts[m.type] = counts.get(m.type, 0) + 1
    return {"total": len(matches), "by_type": counts}
