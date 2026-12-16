"""Text statistics, similarity and glossary extraction.

Three things a localisation team asks for right after validation:

- **How big is this?** Character, word and sentence counts, reading time, and
  how much of the text is in which script.
- **Have we translated this before?** Fuzzy matching against existing strings,
  which is what a translation memory does.
- **What are our terms?** The words that recur across a locale file, so a
  glossary can be built from real usage rather than guesswork.

All deterministic.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from difflib import SequenceMatcher

from .normalize import search_key
from .scripts import profile_scripts

# Indic scripts are denser than Latin: a Devanagari word carries more
# meaning per character, so reading speed is higher than the Latin default.
READING_WPM = {"latin": 200, "indic": 260}


@dataclass
class Stats:
    characters: int
    characters_no_space: int
    words: int
    sentences: int
    lines: int
    longest_word: str
    script: str
    script_mix: dict[str, float]
    reading_seconds: int

    def to_dict(self) -> dict:
        return asdict(self)


def stats(text: str) -> Stats:
    """Counts and reading time for a block of Indic or mixed text."""
    prof = profile_scripts(text)
    raw = [w for w in re.split(r"\s+", text.strip()) if w]
    # Strip sentence punctuation, including the danda and double danda.
    words = [w.strip("।॥.,!?;:\"'()[]{}<>") for w in raw]
    words = [w for w in words if w]
    # Sentence terminators across scripts: danda, double danda, and Latin marks.
    sentences = len([s for s in re.split(r"[।॥.!?]+", text) if s.strip()])
    wpm = READING_WPM["indic"] if prof.primary not in ("latin", "unknown") else READING_WPM["latin"]
    seconds = round(len(words) / wpm * 60) if words else 0

    return Stats(
        characters=len(text),
        characters_no_space=len(re.sub(r"\s", "", text)),
        words=len(words),
        sentences=max(sentences, 1) if words else 0,
        lines=len(text.splitlines()) or 1,
        longest_word=max(words, key=len) if words else "",
        script=prof.primary,
        script_mix=prof.ratio,
        reading_seconds=seconds,
    )


# ---------------------------------------------------------------------------
# Similarity (translation memory)
# ---------------------------------------------------------------------------

@dataclass
class Similar:
    candidate: str
    score: float

    def to_dict(self) -> dict:
        return asdict(self)


def similar(query: str, candidates: list[str], limit: int = 5,
            threshold: float = 0.5) -> list[Similar]:
    """Rank candidates by similarity to the query.

    Compares normalised forms, so digit script and zero-width characters do
    not affect the score. This is the lookup a translation memory performs
    before a translator writes a new string.
    """
    q = search_key(query)
    scored: list[Similar] = []
    for cand in candidates:
        c = search_key(cand)
        if not c:
            continue
        score = SequenceMatcher(None, q, c).ratio()
        if score >= threshold:
            scored.append(Similar(cand, round(score, 3)))
    scored.sort(key=lambda s: s.score, reverse=True)
    return scored[:limit]


# ---------------------------------------------------------------------------
# Glossary extraction
# ---------------------------------------------------------------------------

STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with",
    "is", "are", "was", "were", "be", "been", "this", "that", "these", "those",
    "your", "you", "we", "our", "it", "its", "at", "by", "from", "as", "if",
    "please", "will", "can", "not", "no", "yes",
}


@dataclass
class Term:
    term: str
    occurrences: int
    examples: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


def extract_glossary(base: dict[str, str], target: dict[str, str] | None = None,
                     min_occurrences: int = 2, limit: int = 40) -> list[Term]:
    """Find source words that recur across a locale file.

    A term that appears in several strings is a candidate for the glossary:
    pinning its translation keeps the product consistent. When a target locale
    is supplied, the matching translations are included so a human can see how
    the term is currently rendered.
    """
    counts: dict[str, int] = {}
    examples: dict[str, list[str]] = {}

    for key, src in base.items():
        words = {w.lower() for w in re.findall(r"[^\W\d_]+", src, re.UNICODE)}
        for w in words:
            if len(w) < 3 or w in STOPWORDS:
                continue
            counts[w] = counts.get(w, 0) + 1
            bucket = examples.setdefault(w, [])
            if len(bucket) < 3:
                rendered = target.get(key) if target else None
                bucket.append(f"{src} → {rendered}" if rendered else src)

    terms = [
        Term(w, n, examples[w])
        for w, n in counts.items()
        if n >= min_occurrences
    ]
    terms.sort(key=lambda t: (-t.occurrences, t.term))
    return terms[:limit]
