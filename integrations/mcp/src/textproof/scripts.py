"""Script detection and transliteration for Indic languages.

Everything here is deterministic. No model is involved, so results are
reproducible and instant. That matters: a validator that guesses is worse
than no validator.
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Script ranges
# ---------------------------------------------------------------------------

SCRIPTS: dict[str, tuple[int, int]] = {
    "devanagari": (0x0900, 0x097F),
    "bengali": (0x0980, 0x09FF),
    "gurmukhi": (0x0A00, 0x0A7F),
    "gujarati": (0x0A80, 0x0AFF),
    "oriya": (0x0B00, 0x0B7F),
    "tamil": (0x0B80, 0x0BFF),
    "telugu": (0x0C00, 0x0C7F),
    "kannada": (0x0C80, 0x0CFF),
    "malayalam": (0x0D00, 0x0D7F),
    "sinhala": (0x0D80, 0x0DFF),
}

# Languages Terminus 1 targets, mapped to the script they are written in.
LANGUAGE_SCRIPT: dict[str, str] = {
    "hi": "devanagari",
    "mr": "devanagari",
    "bn": "bengali",
    "gu": "gujarati",
    "ta": "tamil",
    "te": "telugu",
    "kn": "kannada",
    "ml": "malayalam",
    "en": "latin",
}

SCRIPT_LANGUAGE: dict[str, list[str]] = {
    "devanagari": ["hi", "mr"],
    "bengali": ["bn"],
    "gujarati": ["gu"],
    "tamil": ["ta"],
    "telugu": ["te"],
    "kannada": ["kn"],
    "malayalam": ["ml"],
    "latin": ["en"],
}

SCRIPT_NAMES = {
    "devanagari": "Devanagari",
    "bengali": "Bengali",
    "gurmukhi": "Gurmukhi",
    "gujarati": "Gujarati",
    "oriya": "Odia",
    "tamil": "Tamil",
    "telugu": "Telugu",
    "kannada": "Kannada",
    "malayalam": "Malayalam",
    "sinhala": "Sinhala",
    "latin": "Latin",
    "common": "Common",
}


def script_of_char(ch: str) -> str:
    """Return the script name for a single character."""
    cp = ord(ch)
    for name, (lo, hi) in SCRIPTS.items():
        if lo <= cp <= hi:
            return name
    if ch.isascii() and ch.isalpha():
        return "latin"
    if 0x00C0 <= cp <= 0x024F and ch.isalpha():
        return "latin"
    if ch.isdigit() or ch.isspace() or unicodedata.category(ch).startswith("P"):
        return "common"
    return "other"


@dataclass
class ScriptProfile:
    """What scripts a string is written in, and in what proportion."""

    primary: str
    counts: dict[str, int] = field(default_factory=dict)
    total_letters: int = 0

    @property
    def mixed(self) -> bool:
        """True when two or more writing scripts carry real weight."""
        significant = [s for s, n in self.counts.items() if s not in ("common", "other") and n > 0]
        return len(significant) > 1

    @property
    def ratio(self) -> dict[str, float]:
        if not self.total_letters:
            return {}
        return {
            s: round(n / self.total_letters, 3)
            for s, n in self.counts.items()
            if s not in ("common", "other")
        }


def profile_scripts(text: str) -> ScriptProfile:
    """Count letters per script and pick the dominant one."""
    counts: dict[str, int] = {}
    total = 0
    for ch in text:
        if not ch.isalpha():
            continue
        s = script_of_char(ch)
        if s in ("common", "other"):
            continue
        counts[s] = counts.get(s, 0) + 1
        total += 1
    if not counts:
        return ScriptProfile(primary="unknown", counts={}, total_letters=0)
    primary = max(counts, key=lambda k: counts[k])
    return ScriptProfile(primary=primary, counts=counts, total_letters=total)


def detect(text: str) -> dict:
    """Detect script, candidate languages, and code-mixing.

    Deterministic. Language disambiguation inside a shared script (Hindi vs
    Marathi, both Devanagari) is reported as a candidate list rather than a
    guess.
    """
    prof = profile_scripts(text)
    if prof.primary == "unknown":
        return {
            "script": "unknown",
            "script_name": "Unknown",
            "languages": [],
            "mixed": False,
            "ratios": {},
            "letters": 0,
        }
    return {
        "script": prof.primary,
        "script_name": SCRIPT_NAMES.get(prof.primary, prof.primary),
        "languages": SCRIPT_LANGUAGE.get(prof.primary, []),
        "mixed": prof.mixed,
        "ratios": prof.ratio,
        "letters": prof.total_letters,
    }


# ---------------------------------------------------------------------------
# Devanagari <-> Latin (ISO 15919)
# ---------------------------------------------------------------------------

# Consonants carry an inherent 'a' unless a virama or matra follows.
DEV_CONSONANTS: dict[str, str] = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ṅ",
    "च": "c", "छ": "ch", "ज": "j", "झ": "jh", "ञ": "ñ",
    "ट": "ṭ", "ठ": "ṭh", "ड": "ḍ", "ढ": "ḍh", "ण": "ṇ",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v",
    "श": "ś", "ष": "ṣ", "स": "s", "ह": "h",
    "ळ": "ḷ", "क़": "q", "ख़": "ḵ", "ग़": "ġ", "ज़": "z",
    "ड़": "ṛ", "ढ़": "ṛh", "फ़": "f", "य़": "ẏ",
}

DEV_VOWELS: dict[str, str] = {
    "अ": "a", "आ": "ā", "इ": "i", "ई": "ī", "उ": "u", "ऊ": "ū",
    "ऋ": "r̥", "ॠ": "r̥̄", "ऌ": "l̥", "ए": "e", "ऐ": "ai",
    "ओ": "o", "औ": "au", "ऍ": "ê", "ऑ": "ô",
}

DEV_MATRAS: dict[str, str] = {
    "ा": "ā", "ि": "i", "ी": "ī", "ु": "u", "ू": "ū",
    "ृ": "r̥", "ॄ": "r̥̄", "ॢ": "l̥", "े": "e", "ै": "ai",
    "ो": "o", "ौ": "au", "ॅ": "ê", "ॉ": "ô",
}

DEV_SIGNS: dict[str, str] = {
    "ं": "ṃ", "ँ": "m̐", "ः": "ḥ", "ऽ": "'", "।": ".",
}

VIRAMA = "्"
NUKTA = "़"

DEV_DIGITS = {chr(0x0966 + i): str(i) for i in range(10)}

# Reverse maps, longest key first so greedy matching works.
LATIN_TO_DEV_CONSONANT = {v: k for k, v in DEV_CONSONANTS.items()}
LATIN_TO_DEV_VOWEL = {v: k for k, v in DEV_VOWELS.items()}
LATIN_TO_DEV_MATRA = {v: k for k, v in DEV_MATRAS.items()}
LATIN_TO_DEV_SIGN = {v: k for k, v in DEV_SIGNS.items()}


def romanize(text: str) -> str:
    """Transliterate Devanagari to Latin (ISO 15919).

    Handles the abugida properly: a consonant emits its inherent 'a' unless a
    virama suppresses it or a matra replaces it.
    """
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]

        # Two-character consonant clusters (nukta forms).
        pair = text[i : i + 2]
        if pair in DEV_CONSONANTS:
            base = DEV_CONSONANTS[pair]
            i += 2
            nxt = text[i] if i < n else ""
            if nxt == VIRAMA:
                out.append(base)
                i += 1
            elif nxt in DEV_MATRAS:
                out.append(base + DEV_MATRAS[nxt])
                i += 1
            else:
                out.append(base + "a")
            continue

        if ch in DEV_CONSONANTS:
            base = DEV_CONSONANTS[ch]
            i += 1
            nxt = text[i] if i < n else ""
            if nxt == VIRAMA:
                out.append(base)
                i += 1
            elif nxt in DEV_MATRAS:
                out.append(base + DEV_MATRAS[nxt])
                i += 1
            else:
                out.append(base + "a")
            continue

        if ch in DEV_VOWELS:
            out.append(DEV_VOWELS[ch])
            i += 1
            continue

        if ch in DEV_SIGNS:
            out.append(DEV_SIGNS[ch])
            i += 1
            continue

        if ch in DEV_DIGITS:
            out.append(DEV_DIGITS[ch])
            i += 1
            continue

        if ch in (VIRAMA, NUKTA):
            i += 1
            continue

        out.append(ch)
        i += 1

    return "".join(out)


def _latin_tokens() -> list[str]:
    keys = set(LATIN_TO_DEV_CONSONANT) | set(LATIN_TO_DEV_VOWEL) | set(LATIN_TO_DEV_MATRA) | set(LATIN_TO_DEV_SIGN)
    return sorted(keys, key=len, reverse=True)


_LATIN_KEYS = _latin_tokens()


def devanagari(text: str) -> str:
    """Transliterate Latin (ISO 15919) back to Devanagari.

    Greedy longest-match. Ambiguous by nature — Latin cannot distinguish
    'a' as inherent vowel from 'a' as a separate vowel — so this is a
    best-effort inverse, not a round-trip guarantee.
    """
    out: list[str] = []
    i = 0
    n = len(text)
    pending_consonant = False

    while i < n:
        # A bare 'a' right after a consonant is the inherent vowel: it emits
        # nothing. Check this before the key table, or 'a' would match the
        # independent vowel अ and produce a spurious virama.
        if pending_consonant and text[i] == "a" and text[i : i + 2] not in ("ai", "au"):
            pending_consonant = False
            i += 1
            continue

        matched = False
        for key in _LATIN_KEYS:
            if text.startswith(key, i):
                if key in LATIN_TO_DEV_CONSONANT:
                    if pending_consonant:
                        out.append(VIRAMA)
                    out.append(LATIN_TO_DEV_CONSONANT[key])
                    pending_consonant = True
                elif key in LATIN_TO_DEV_MATRA:
                    if pending_consonant:
                        out.append(LATIN_TO_DEV_MATRA[key])
                        pending_consonant = False
                    else:
                        out.append(LATIN_TO_DEV_VOWEL.get(key, key))
                elif key in LATIN_TO_DEV_VOWEL:
                    if pending_consonant:
                        out.append(VIRAMA)
                        pending_consonant = False
                    out.append(LATIN_TO_DEV_VOWEL[key])
                else:
                    if pending_consonant:
                        out.append(VIRAMA)
                        pending_consonant = False
                    out.append(LATIN_TO_DEV_SIGN[key])
                i += len(key)
                matched = True
                break
        if matched:
            continue

        ch = text[i]
        if pending_consonant:
            # A bare 'a' after a consonant is the inherent vowel: emit nothing.
            if ch == "a":
                pending_consonant = False
                i += 1
                continue
            out.append(VIRAMA)
            pending_consonant = False
        out.append(ch)
        i += 1

    if pending_consonant:
        out.append(VIRAMA)
    return "".join(out)


def transliterate(text: str, direction: str = "romanize") -> str:
    """Public entry point. direction is 'romanize' or 'devanagari'."""
    if direction == "romanize":
        return romanize(text)
    if direction == "devanagari":
        return devanagari(text)
    raise ValueError(f"unknown direction: {direction!r} (use 'romanize' or 'devanagari')")


def slugify(text: str) -> str:
    """ASCII slug from Indic text, for URLs and filenames."""
    roman = romanize(text)
    decomposed = unicodedata.normalize("NFKD", roman)
    ascii_only = "".join(c for c in decomposed if not unicodedata.combining(c))
    out = []
    for ch in ascii_only.lower():
        if ch.isalnum():
            out.append(ch)
        elif out and out[-1] != "-":
            out.append("-")
    return "".join(out).strip("-")
