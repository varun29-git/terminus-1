"""Indic text normalisation.

The same Hindi word can be encoded several ways, and they do not compare
equal. That breaks search, deduplication, and every `if a == b` in a product.

Three real problems this fixes:

1. **Nukta forms.** क़ is either U+0958 (precomposed) or क + U+093C
   (decomposed). Unicode composition-excludes these, so NFC alone does not
   settle it.

2. **Zero-width joiners.** ZWJ and ZWNJ are meaningful in Indic conjuncts but
   are also pasted in by editors at random. They make identical-looking text
   compare unequal.

3. **Digit scripts.** १२३ and 123 are the same number. Search and validation
   need one canonical form.
"""
from __future__ import annotations

import re
import unicodedata

from .numbers import has_indic_digits, to_ascii_digits

ZW = {"\u200b", "\u200c", "\u200d", "\ufeff"}  # ZWSP, ZWNJ, ZWJ, BOM

# Devanagari nukta letters that Unicode composition-excludes.
NUKTA_PAIRS = {
    "\u0958": "\u0915\u093c",  # क़
    "\u0959": "\u0916\u093c",  # ख़
    "\u095a": "\u0917\u093c",  # ग़
    "\u095b": "\u091c\u093c",  # ज़
    "\u095c": "\u0921\u093c",  # ड़
    "\u095d": "\u0922\u093c",  # ढ़
    "\u095e": "\u092b\u093c",  # फ़
    "\u095f": "\u092f\u093c",  # य़
}


def normalize(text: str, form: str = "NFC", strip_zw: bool = True,
              ascii_digits: bool = False, collapse_space: bool = True) -> str:
    """Canonicalise Indic text for comparison and storage."""
    out = text
    for composed, decomposed in NUKTA_PAIRS.items():
        out = out.replace(composed, decomposed)
    out = unicodedata.normalize(form, out)
    if strip_zw:
        out = "".join(ch for ch in out if ch not in ZW)
    if ascii_digits:
        out = to_ascii_digits(out)
    if collapse_space:
        out = re.sub(r"[ \t\u00a0]+", " ", out).strip()
    return out


def search_key(text: str) -> str:
    """Aggressive normalisation for search and deduplication.

    Strips zero-width characters, normalises digits to ASCII, removes
    punctuation, and collapses whitespace. Two strings with the same key are
    the same content for search purposes.
    """
    out = normalize(text, ascii_digits=True)
    out = "".join(ch if (ch.isalnum() or ch.isspace()) else " " for ch in out)
    return re.sub(r"\s+", " ", out).strip().lower()


def find_issues(text: str) -> list[dict]:
    """Report normalisation problems without changing the text."""
    issues: list[dict] = []

    for composed, decomposed in NUKTA_PAIRS.items():
        if composed in text:
            issues.append({
                "code": "precomposed_nukta",
                "char": composed,
                "message": f"U+{ord(composed):04X} should be written as "
                           f"U+{ord(decomposed[0]):04X} U+{ord(decomposed[1]):04X}",
            })

    zw_found = [ch for ch in text if ch in ZW]
    if zw_found:
        issues.append({
            "code": "zero_width",
            "count": len(zw_found),
            "message": f"{len(zw_found)} zero-width character(s) present; "
                       "they make identical-looking text compare unequal",
        })

    if has_indic_digits(text):
        issues.append({
            "code": "indic_digits",
            "message": "contains non-ASCII digits; normalise before matching",
        })

    if re.search(r"[ \t\u00a0]{2,}", text):
        issues.append({"code": "repeated_space", "message": "repeated whitespace"})

    if text != text.strip():
        issues.append({"code": "outer_whitespace", "message": "leading or trailing whitespace"})

    if unicodedata.normalize("NFC", text) != text:
        issues.append({"code": "not_nfc", "message": "text is not in NFC form"})

    return issues


def same(a: str, b: str) -> bool:
    """True when two strings are the same content after normalisation."""
    return search_key(a) == search_key(b)
