"""Locale diagnostics.

Every check here is deterministic. Nothing is guessed by a model, so a
diagnostic is either a real defect or a documented heuristic — never a
hallucination. That is the whole point: a validator you cannot trust is
worse than no validator.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from typing import Iterable

from .scripts import LANGUAGE_SCRIPT, SCRIPT_NAMES, profile_scripts

SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}

# Strings that are legitimately identical across locales.
IDENTICAL_OK = {
    "ok", "okay", "yes", "no", "on", "off", "email", "sms", "api", "url",
    "id", "pdf", "csv", "json", "html", "http", "https", "www", "faq",
}

# CLDR plural categories.
PLURAL_CATEGORIES = {"zero", "one", "two", "few", "many", "other"}

# Languages whose plural rules need more than one/other.
MULTI_PLURAL = {"en", "hi", "bn", "ta", "te", "kn", "ml", "mr", "gu"}


@dataclass
class Diagnostic:
    severity: str
    code: str
    key: str
    message: str
    base: str | None = None
    target: str | None = None

    def to_dict(self) -> dict:
        return {k: v for k, v in asdict(self).items() if v is not None}


# ---------------------------------------------------------------------------
# Placeholder extraction
# ---------------------------------------------------------------------------

def _top_level_braces(text: str) -> list[str]:
    """Return the contents of every top-level {...} group, nesting aware."""
    groups: list[str] = []
    depth = 0
    start = -1
    for i, ch in enumerate(text):
        if ch == "{":
            if depth == 0:
                start = i + 1
            depth += 1
        elif ch == "}":
            if depth > 0:
                depth -= 1
                if depth == 0 and start >= 0:
                    groups.append(text[start:i])
                    start = -1
    return groups


def extract_placeholders(text: str) -> set[str]:
    """Collect every interpolation token in a string.

    Handles ICU/i18next {name}, Handlebars {{name}}, printf %s / %1$s,
    Python %(name)s, and template ${name}.
    """
    found: set[str] = set()

    # Handlebars {{name}} — strip first so the brace scanner does not see it.
    for m in re.finditer(r"\{\{\s*([A-Za-z0-9_.]+)\s*\}\}", text):
        found.add(m.group(1))
    stripped = re.sub(r"\{\{\s*[A-Za-z0-9_.]+\s*\}\}", "", text)

    for group in _top_level_braces(stripped):
        head = group.split(",", 1)[0].strip()
        if head and re.fullmatch(r"[A-Za-z0-9_.]+", head):
            found.add(head)

    for m in re.finditer(r"\$\{\s*([A-Za-z0-9_.]+)\s*\}", text):
        found.add(m.group(1))
    for m in re.finditer(r"%\(([A-Za-z0-9_]+)\)[sdif]", text):
        found.add(m.group(1))
    for m in re.finditer(r"%(?:\d+\$)?[sdif]", text):
        found.add(m.group(0))

    return found


def extract_plural_categories(text: str) -> set[str]:
    """Return the CLDR categories used by any ICU plural/select in the string."""
    cats: set[str] = set()
    for group in _top_level_braces(text):
        if not re.search(r",\s*(plural|selectordinal)\s*,", group):
            continue
        for m in re.finditer(r"(?:^|[\s}])(zero|one|two|few|many|other)\s*\{", group):
            cats.add(m.group(1))
    return cats


def extract_html_tags(text: str) -> set[str]:
    return {m.group(1).lower() for m in re.finditer(r"<\s*/?\s*([a-zA-Z][a-zA-Z0-9]*)", text)}


# ---------------------------------------------------------------------------
# Individual checks
# ---------------------------------------------------------------------------

def _check_placeholders(key: str, base: str, target: str) -> list[Diagnostic]:
    out: list[Diagnostic] = []
    b = extract_placeholders(base)
    t = extract_placeholders(target)
    missing = b - t
    extra = t - b
    if missing:
        out.append(Diagnostic(
            "error", "placeholder_missing", key,
            f"placeholder(s) {sorted(missing)} present in base but missing in target",
            base, target,
        ))
    if extra:
        out.append(Diagnostic(
            "error", "placeholder_extra", key,
            f"placeholder(s) {sorted(extra)} in target do not exist in base",
            base, target,
        ))
    return out


def _check_plurals(key: str, base: str, target: str) -> list[Diagnostic]:
    out: list[Diagnostic] = []
    b = extract_plural_categories(base)
    if not b:
        return out
    t = extract_plural_categories(target)
    if "other" not in t:
        out.append(Diagnostic(
            "error", "plural_missing_other", key,
            "ICU plural in target has no 'other' branch; CLDR requires it",
            base, target,
        ))
    missing = b - t
    if missing:
        out.append(Diagnostic(
            "warning", "plural_category_missing", key,
            f"plural categor(ies) {sorted(missing)} used in base but absent in target",
            base, target,
        ))
    return out


def _strip_markup(text: str) -> str:
    """Remove interpolation and ICU syntax before script profiling.

    ICU keywords (count, plural, one, other) are Latin by definition, so
    leaving them in makes every plural string look like a script mismatch.
    """
    out = re.sub(r"\{\{[^}]*\}\}", " ", text)
    out = re.sub(r"\$\{[^}]*\}", " ", out)
    out = re.sub(r"%\([A-Za-z0-9_]+\)[sdif]", " ", out)
    out = re.sub(r"%(?:\d+\$)?[sdif]", " ", out)
    # Collapse nested braces from the inside out.
    prev = None
    while prev != out:
        prev = out
        out = re.sub(r"\{[^{}]*\}", " ", out)
    out = re.sub(r"<[^>]+>", " ", out)
    return out


def _check_script(key: str, target: str, locale: str) -> list[Diagnostic]:
    expected = LANGUAGE_SCRIPT.get(locale)
    if not expected or expected == "latin":
        return []
    prof = profile_scripts(_strip_markup(target))
    if prof.primary == "unknown":
        return []
    if prof.primary == expected:
        return []
    # Allow a small amount of Latin (brand names, product names).
    latin = prof.counts.get("latin", 0)
    if latin and latin / max(prof.total_letters, 1) > 0.5:
        return [Diagnostic(
            "error", "script_mismatch", key,
            f"expected {SCRIPT_NAMES.get(expected, expected)} for '{locale}' "
            f"but the value is mostly {SCRIPT_NAMES.get(prof.primary, prof.primary)}",
            None, target,
        )]
    return [Diagnostic(
        "warning", "script_mixed", key,
        f"value mixes {SCRIPT_NAMES.get(prof.primary, prof.primary)} into a "
        f"{SCRIPT_NAMES.get(expected, expected)} locale",
        None, target,
    )]


def _check_length(key: str, base: str, target: str, threshold: float) -> list[Diagnostic]:
    if not base or not target:
        return []
    # Short strings are exactly where overflow hurts: a button label that
    # doubles in length breaks the layout. Only skip near-empty values.
    if len(base) < 4:
        return []
    ratio = len(target) / len(base)
    if ratio <= threshold:
        return []
    severity = "warning" if ratio < threshold * 1.5 else "error"
    return [Diagnostic(
        severity, "length_overflow", key,
        f"target is {ratio:.1f}x the base length ({len(target)} vs {len(base)} chars); "
        f"check the UI has room",
        base, target,
    )]


def _check_html(key: str, base: str, target: str) -> list[Diagnostic]:
    b = extract_html_tags(base)
    t = extract_html_tags(target)
    if b == t:
        return []
    return [Diagnostic(
        "error", "html_tag_mismatch", key,
        f"HTML tags differ: base has {sorted(b)}, target has {sorted(t)}",
        base, target,
    )]


def _check_untranslated(key: str, base: str, target: str, locale: str) -> list[Diagnostic]:
    if locale == "en":
        return []
    if base.strip() != target.strip():
        return []
    if not any(c.isalpha() for c in base):
        return []
    if base.strip().lower() in IDENTICAL_OK:
        return []
    if len(base.strip()) <= 3:
        return []
    return [Diagnostic(
        "warning", "untranslated", key,
        "target is identical to base; likely not translated",
        base, target,
    )]


def _check_whitespace(key: str, base: str, target: str) -> list[Diagnostic]:
    out: list[Diagnostic] = []
    if base != base.strip() and target == target.strip():
        out.append(Diagnostic(
            "info", "whitespace_trimmed", key,
            "base has leading/trailing whitespace that the target lost",
            base, target,
        ))
    return out


# ---------------------------------------------------------------------------
# Entry points
# ---------------------------------------------------------------------------

def validate_pair(
    base: dict[str, str],
    target: dict[str, str],
    locale: str,
    length_threshold: float = 1.6,
) -> list[Diagnostic]:
    """Compare a base locale against one translation."""
    out: list[Diagnostic] = []

    for key in base:
        if key not in target:
            out.append(Diagnostic("error", "missing_key", key, "key missing from target locale", base[key], None))
            continue
        b, t = base[key], target[key]
        if not t.strip():
            out.append(Diagnostic("error", "empty_value", key, "target value is empty", b, t))
            continue
        out.extend(_check_placeholders(key, b, t))
        out.extend(_check_plurals(key, b, t))
        out.extend(_check_html(key, b, t))
        out.extend(_check_script(key, t, locale))
        out.extend(_check_length(key, b, t, length_threshold))
        out.extend(_check_untranslated(key, b, t, locale))
        out.extend(_check_whitespace(key, b, t))

    for key in target:
        if key not in base:
            out.append(Diagnostic("info", "extra_key", key, "key exists in target but not in base", None, target[key]))

    out.sort(key=lambda d: (SEVERITY_ORDER.get(d.severity, 9), d.key, d.code))
    return out


def check_consistency(base: dict[str, str], target: dict[str, str]) -> list[Diagnostic]:
    """The same source string should get the same translation everywhere.

    Inconsistent terminology is one of the most common localisation defects:
    "Save" becomes सहेजें in one place and बचाएं in another, and the product
    reads as if two different people translated it. Deterministic.
    """
    by_source: dict[str, list[tuple[str, str]]] = {}
    for key, src in base.items():
        if key not in target:
            continue
        cleaned = src.strip()
        if not cleaned or not any(c.isalpha() for c in cleaned):
            continue
        by_source.setdefault(cleaned, []).append((key, target[key].strip()))

    out: list[Diagnostic] = []
    for src, pairs in by_source.items():
        if len(pairs) < 2:
            continue
        variants = {t for _, t in pairs}
        if len(variants) > 1:
            keys = [k for k, _ in pairs]
            out.append(Diagnostic(
                "warning", "inconsistent_translation", keys[0],
                f"source {src!r} is translated {len(variants)} different ways "
                f"across {keys}: {sorted(variants)}",
                src, " | ".join(sorted(variants)),
            ))
    return out


def summarize(diagnostics: Iterable[Diagnostic]) -> dict:
    counts = {"error": 0, "warning": 0, "info": 0}
    by_code: dict[str, int] = {}
    for d in diagnostics:
        counts[d.severity] = counts.get(d.severity, 0) + 1
        by_code[d.code] = by_code.get(d.code, 0) + 1
    return {"counts": counts, "by_code": by_code, "total": sum(counts.values())}


def check_string(text: str, locale: str, base: str | None = None) -> list[Diagnostic]:
    """Diagnostics for a single string, with no base to compare against."""
    out: list[Diagnostic] = []
    if not text.strip():
        return [Diagnostic("error", "empty_value", "<string>", "value is empty")]
    out.extend(_check_script("<string>", text, locale))
    if base is not None:
        out.extend(_check_placeholders("<string>", base, text))
        out.extend(_check_plurals("<string>", base, text))
        out.extend(_check_html("<string>", base, text))
        out.extend(_check_length("<string>", base, text, 1.6))
    return out
