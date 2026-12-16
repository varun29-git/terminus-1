"""textproof — the missing standard library for Indic text.

Thirty-one tools in six groups:

  see    detect_language, transliterate, slugify
  say    translate, transcreate
  ship   audit_locales, validate_locale, check_string, check_consistency
  catch  lint_i18n, generate_test_data, list_locales
  data   detect_pii, redact_pii, format_number, convert_digits,
         normalize_text, parse_address, parse_date, parse_currency,
         normalize_phone, parse_vehicle, text_stats, find_similar,
         extract_glossary
  sci    parse_quantity, convert_unit, parse_scientific, parse_citation,
         parse_statistic, parse_chemical

Everything except `say` is deterministic and runs offline. Only `say` needs a
model, and it says so when one is not running.
"""
from __future__ import annotations

import functools
import json

from mcp.server.mcpserver import MCPServer

from . import (
    address,
    dates,
    guard,
    identifiers,
    lint,
    locales,
    normalize,
    numbers,
    pii,
    science,
    scripts,
    testdata,
    text,
    validate,
)
from .backend import ModelUnavailable, get_backend

server = MCPServer(
    name="textproof",
    version="0.1.0",
    instructions=(
        "Deterministic text intelligence. Use these tools whenever a task needs "
        "precise parsing, conversion or validation that a language model cannot "
        "be trusted to do by eye: physical quantities and unit conversion, "
        "scientific notation, citations, statistics, chemical formulas, Indian "
        "PII, dates, currency, phone numbers, vehicle registrations, addresses, "
        "Unicode normalisation, and localisation validation. "
        "validate_locale, lint_i18n and detect_pii are deterministic and should "
        "be run rather than guessed; they catch dropped placeholders, broken ICU "
        "plurals, script mismatches, UI overflow and personal data before a user "
        "sees them."
    ),
)


def _json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)


def safe(fn):
    """Guarantee a tool never raises and never does unbounded work.

    Every string argument is length-checked, and any exception becomes a
    readable error string. An agent should never see a traceback, and a
    malformed call should never take the server down.
    """
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            for value in list(args) + list(kwargs.values()):
                if isinstance(value, str):
                    guard.check_text(value)
            return fn(*args, **kwargs)
        except guard.GuardError as exc:
            return f"error: {exc}"
        except Exception as exc:  # noqa: BLE001 - the point is to contain it
            return f"error: {type(exc).__name__}: {exc}"
    return wrapper


# ---------------------------------------------------------------------------
# see
# ---------------------------------------------------------------------------

@server.tool()
@safe
def detect_language(text: str) -> str:
    """Identify the script and candidate languages of a string.

    Deterministic and offline. Reports the dominant script, the languages that
    use it, and whether the string is code-mixed (e.g. Hinglish).

    Example: detect_language("नमस्ते दुनिया") -> script devanagari, languages [hi, mr]
    """
    return _json(scripts.detect(text))


@server.tool()
@safe
def transliterate(text: str, direction: str = "romanize") -> str:
    """Convert between Devanagari and Latin script (ISO 15919).

    direction="romanize" turns Devanagari into Latin with diacritics
    (नमस्ते -> namaste). direction="devanagari" turns Latin back into
    Devanagari (namaste -> नमस्ते). Deterministic and offline.

    Use this for search keys, URL slugs, sorting, and normalising user input.
    It is script conversion, not translation.
    """
    try:
        return scripts.transliterate(text, direction)
    except ValueError as exc:
        return f"error: {exc}"


@server.tool()
@safe
def slugify(text: str) -> str:
    """Turn Indic text into an ASCII slug suitable for URLs and filenames.

    Example: slugify("भारत") -> "bharata". Deterministic and offline.
    """
    return scripts.slugify(text)


# ---------------------------------------------------------------------------
# say  (needs a model)
# ---------------------------------------------------------------------------

@server.tool()
@safe
def translate(text: str, target: str, register: str = "neutral", glossary: str = "") -> str:
    """Translate a UI string into an Indic language.

    target is a locale code: hi, bn, ta, te, kn, ml, mr, gu.
    register is formal, neutral or casual.
    glossary is optional "term=rendering; term=rendering" to pin product terms.

    Placeholders and HTML tags are preserved. Needs a running model endpoint;
    set TERMINUS_BASE_URL (default http://localhost:11434/v1).
    """
    gl = {}
    if glossary.strip():
        for pair in glossary.split(";"):
            if "=" in pair:
                k, v = pair.split("=", 1)
                gl[k.strip()] = v.strip()
    try:
        return get_backend().translate(text, target, register, gl or None)
    except ModelUnavailable as exc:
        return f"error: {exc}"


@server.tool()
@safe
def transcreate(text: str, target: str, tone: str = "friendly") -> str:
    """Rewrite a message for an Indian audience rather than translating it literally.

    Adapts idiom, formality and cultural reference. Use for marketing copy,
    onboarding, and error messages where a literal translation reads foreign.
    Needs a running model endpoint.
    """
    try:
        return get_backend().transcreate(text, target, tone)
    except ModelUnavailable as exc:
        return f"error: {exc}"


# ---------------------------------------------------------------------------
# ship
# ---------------------------------------------------------------------------

@server.tool()
@safe
def audit_locales(path: str) -> str:
    """Inventory the locale files under a directory and report coverage.

    Finds JSON, YAML, .properties, .po and .strings files, groups them by
    directory, guesses each locale code, and reports key counts plus how many
    keys each translation is missing relative to the base locale.

    Deterministic and offline. Run this first when asked to localise a project.
    """
    root = guard.check_path(path)
    files = locales.find_locale_files(root)
    if not files:
        return _json({"path": str(root), "files": [], "note": "no locale files found"})

    groups: dict[str, list[dict]] = {}
    for f in files:
        code = locales.guess_locale_code(f)
        try:
            data = locales.load_locale(f)
        except Exception as exc:
            groups.setdefault(str(f.parent), []).append(
                {"file": str(f), "locale": code, "error": str(exc)}
            )
            continue
        groups.setdefault(str(f.parent), []).append(
            {"file": str(f), "locale": code, "keys": len(data)}
        )

    report = []
    for directory, entries in groups.items():
        base = next((e for e in entries if e.get("locale") == "en"), None)
        base_keys: set[str] = set()
        if base and "keys" in base:
            base_keys = set(locales.load_locale(base["file"]))
        for e in entries:
            if base_keys and "keys" in e:
                e["missing_vs_base"] = len(base_keys - set(locales.load_locale(e["file"])))
        report.append({"directory": directory, "locales": entries})

    return _json({"path": str(root), "groups": report})


@server.tool()
@safe
def validate_locale(base_path: str, target_path: str, locale: str = "", length_threshold: float = 1.6) -> str:
    """Check a translation file against its base locale and return diagnostics.

    This is the core tool. It is deterministic and offline, and it catches the
    defects that ship silently:

      placeholder_missing / placeholder_extra   a {name} was dropped or invented
      plural_missing_other                      ICU plural lost its 'other' branch
      script_mismatch                           Hindi file containing Latin text
      html_tag_mismatch                         <b> lost in translation
      length_overflow                           target far longer than base
      untranslated                              value identical to English
      missing_key / extra_key / empty_value

    locale is inferred from the filename when omitted. Run this after every
    localisation change.
    """
    try:
        base = locales.load_locale(guard.check_path(base_path))
        target = locales.load_locale(guard.check_path(target_path))
    except Exception as exc:
        return f"error: {exc}"

    code = locale or locales.guess_locale_code(target_path)
    diags = validate.validate_pair(base, target, code, length_threshold)
    return _json({
        "locale": code,
        "base": base_path,
        "target": target_path,
        "summary": validate.summarize(diags),
        "diagnostics": [d.to_dict() for d in diags],
    })


@server.tool()
@safe
def check_string(text: str, locale: str, base: str = "") -> str:
    """Run diagnostics on a single string, optionally against its English source.

    Use before committing a hand-written translation, or to check a string an
    agent just generated. Deterministic and offline.
    """
    diags = validate.check_string(text, locale, base or None)
    return _json({"locale": locale, "summary": validate.summarize(diags),
                  "diagnostics": [d.to_dict() for d in diags]})


# ---------------------------------------------------------------------------
# catch
# ---------------------------------------------------------------------------

@server.tool()
@safe
def lint_i18n(path: str) -> str:
    """Scan source code for localisation anti-patterns.

    Finds string concatenation of translatable text, locale-less date and
    number formatting, hardcoded date shapes and currency symbols, and literal
    UI text that never reaches the translation layer.

    Deterministic and offline. Heuristic, not a compiler: each finding names
    the pattern it matched so you can judge it in one glance.
    """
    try:
        findings = lint.lint_tree(guard.check_path(path))
    except Exception as exc:
        return f"error: {exc}"
    return _json({
        "path": path,
        "summary": lint.summarize(findings),
        "findings": [f.to_dict() for f in findings[:200]],
    })


@server.tool()
@safe
def check_consistency(base_path: str, target_path: str) -> str:
    """Find source strings that were translated inconsistently.

    If "Save" becomes सहेजें in one key and बचाएं in another, the product
    reads as if two different people translated it. This groups every repeated
    source string and reports the ones with more than one rendering.

    Deterministic and offline. Run alongside validate_locale.
    """
    try:
        base = locales.load_locale(guard.check_path(base_path))
        target = locales.load_locale(guard.check_path(target_path))
    except Exception as exc:
        return f"error: {exc}"

    diags = validate.check_consistency(base, target)
    return _json({
        "base": base_path,
        "target": target_path,
        "summary": validate.summarize(diags),
        "diagnostics": [d.to_dict() for d in diags],
    })


@server.tool()
@safe
def generate_test_data(locale: str, kind: str = "full_name", count: int = 5, seed: int = 0) -> str:
    """Generate realistic test data for a locale.

    kind is one of: name, full_name, address, phone, currency, date, sentence.
    Use this instead of translating "John Doe" — real names have the right
    length and phonology, so truncation and layout bugs surface in testing.

    Deterministic and offline. Pass a seed for reproducible output.
    """
    try:
        values = testdata.generate(locale, kind, count, seed or None)
    except ValueError as exc:
        return f"error: {exc}"
    return _json({"locale": locale, "kind": kind, "values": values})


@server.tool()
@safe
def list_locales() -> str:
    """List the locales this server supports, with currency and date order."""
    return _json({"locales": testdata.locales()})


# ---------------------------------------------------------------------------
# data — Indian identifiers, numbers, addresses, normalisation
# ---------------------------------------------------------------------------

@server.tool()
@safe
def detect_pii(text: str, types: str = "") -> str:
    """Find Indian personal data in a string, including Indic-script digits.

    Detects Aadhaar (Verhoeff-checked), PAN, GSTIN, IFSC, UPI, phone, vehicle
    registration, email and card numbers. An Aadhaar written as
    १२३४ ५६७८ ९०१२ is caught the same as 1234 5678 9012.

    types is an optional comma-separated filter, e.g. "aadhaar,pan".
    Deterministic and offline. Relevant to DPDP Act 2023 compliance.
    """
    wanted = [t.strip() for t in types.split(",") if t.strip()] or None
    matches = pii.detect(text, wanted)
    return _json({
        "summary": pii.summarize(matches),
        "matches": [m.to_dict() for m in matches],
    })


@server.tool()
@safe
def redact_pii(text: str, types: str = "") -> str:
    """Replace Indian personal data with typed placeholders.

    Returns the redacted text plus what was removed, so the caller can log the
    categories without storing the values. Deterministic and offline.
    """
    wanted = [t.strip() for t in types.split(",") if t.strip()] or None
    redacted, matches = pii.redact(text, types=wanted)
    return _json({
        "redacted": redacted,
        "summary": pii.summarize(matches),
        "removed": [{"type": m.type, "start": m.start, "end": m.end} for m in matches],
    })


@server.tool()
@safe
def format_number(value: str, style: str = "indian") -> str:
    """Format a number the Indian way.

    style="indian"   -> 1,00,000 (lakh/crore grouping, not 100,000)
    style="currency" -> ₹1,00,000
    style="spoken"   -> "1 lakh"

    Deterministic and offline. Western grouping reads as a bug to an Indian
    user; this is the grouping they expect.
    """
    try:
        n = numbers.parse_indian(value)
    except ValueError:
        return f"error: not a number: {value!r}"
    if style == "currency":
        return numbers.format_currency(n)
    if style == "spoken":
        return numbers.spell_indian(int(n))
    return numbers.format_indian(n)


@server.tool()
@safe
def convert_digits(text: str, to: str = "ascii") -> str:
    """Convert between ASCII and Indic digits.

    to="ascii" converts १२३ to 123. to="devanagari" (or bengali, tamil,
    telugu, kannada, malayalam, gujarati, gurmukhi, oriya) converts 123 to
    that script's digits. Deterministic and offline.
    """
    if to == "ascii":
        return numbers.to_ascii_digits(text)
    try:
        return numbers.to_indic_digits(text, to)
    except ValueError as exc:
        return f"error: {exc}"


@server.tool()
@safe
def normalize_text(text: str, ascii_digits: bool = False) -> str:
    """Canonicalise Indic text so equal-looking strings compare equal.

    Fixes precomposed nukta forms, strips zero-width joiners, collapses
    whitespace, and optionally converts Indic digits to ASCII. Use before
    storing, comparing, deduplicating or searching Indic text.

    Deterministic and offline.
    """
    return _json({
        "normalized": normalize.normalize(text, ascii_digits=ascii_digits),
        "issues": normalize.find_issues(text),
        "search_key": normalize.search_key(text),
    })


@server.tool()
@safe
def parse_address(text: str) -> str:
    """Parse an unstructured Indian address into fields.

    Extracts pincode, state, city, landmark, building and area from free text
    like "Flat 4B, Sunrise Apts, Near Andheri Station, Mumbai 400058".
    Works on Latin and Devanagari input.

    Heuristic, not a geocoder: it reports what it could not place rather than
    inventing structure. Deterministic and offline.
    """
    addr = address.parse(text)
    return _json({"fields": addr.to_dict(), "summary": address.summarize(addr)})


@server.tool()
@safe
def parse_date(text: str) -> str:
    """Parse an Indian date into ISO format.

    Handles "15 March 2026", "१५ मार्च २०२६", "15/03/2026", "15-3-26",
    "2026-03-15" and relative words like आज / कल.

    Indian dates are day-first. When a numeric date is genuinely ambiguous
    (03/04/2026), it is read day-first and flagged rather than silently
    guessed. Deterministic and offline.
    """
    return _json(dates.parse(text).to_dict())


@server.tool()
@safe
def parse_currency(text: str) -> str:
    """Parse an Indian money expression into a number.

    "₹1.5 लाख" -> 150000, "2 crore" -> 20000000, "Rs 45,000" -> 45000.
    Understands lakh/crore/thousand in eight scripts. Deterministic and offline.
    """
    return _json(identifiers.parse_currency(text).to_dict())


@server.tool()
@safe
def normalize_phone(text: str) -> str:
    """Normalise an Indian mobile number to E.164 (+91XXXXXXXXXX).

    Accepts +91, a leading 0, spaces and hyphens. Rejects numbers that are not
    valid Indian mobiles (must start 6-9 and be 10 digits).
    Deterministic and offline.
    """
    return _json(identifiers.normalize_phone(text).to_dict())


@server.tool()
@safe
def parse_vehicle(text: str) -> str:
    """Parse an Indian vehicle registration into its parts.

    MH12AB1234 -> state MH (Maharashtra), RTO 12, series AB, number 1234.
    Also handles the Bharat series (21BH1234AB) and Delhi's split series
    (DL 3C AB 1234). Deterministic and offline.
    """
    return _json(identifiers.parse_vehicle(text).to_dict())


@server.tool()
@safe
def text_stats(content: str) -> str:
    """Count characters, words and sentences, and estimate reading time.

    Reports script mix, so you can see how much of a block is Devanagari
    versus Latin. Reading speed is adjusted for Indic scripts, which are
    denser than Latin. Deterministic and offline.
    """
    return _json(text.stats(content).to_dict())


@server.tool()
@safe
def find_similar(query: str, candidates: str, limit: int = 5, threshold: float = 0.5) -> str:
    """Find the closest existing strings to a new one — a translation memory lookup.

    candidates is a newline-separated list. Comparison is on normalised text,
    so digit script and zero-width characters do not affect the score.

    Use before writing a new translation: if a near-identical string already
    exists, reuse it and keep the product consistent. Deterministic and offline.
    """
    pool = [c for c in candidates.splitlines() if c.strip()]
    return _json({"matches": [s.to_dict() for s in text.similar(query, pool, limit, threshold)]})


@server.tool()
@safe
def extract_glossary(base_path: str, target_path: str = "", min_occurrences: int = 2) -> str:
    """Find source terms that recur across a locale file.

    A word that appears in several strings is a glossary candidate: pinning
    its translation keeps the product consistent. When a target locale is
    given, the current rendering is shown next to each example.

    Deterministic and offline.
    """
    try:
        base = locales.load_locale(guard.check_path(base_path))
        target = locales.load_locale(guard.check_path(target_path)) if target_path else None
    except Exception as exc:
        return f"error: {exc}"
    terms = text.extract_glossary(base, target, min_occurrences)
    return _json({"terms": [t.to_dict() for t in terms], "count": len(terms)})



# ---------------------------------------------------------------------------
# sci — scientific text primitives
# ---------------------------------------------------------------------------

@server.tool()
@safe
def parse_quantity(text: str) -> str:
    """Parse a physical quantity and convert it to SI.

    "5 mg/kg" -> value 5, unit mg/kg, dimension mass/mass.
    "37 °C"   -> 310.15 K. "3.2 × 10^5 Pa" -> 320000 Pa.

    Covers length, mass, time, volume, amount, concentration, pressure,
    energy, power, frequency, radioactivity and dose. Deterministic and offline.
    """
    return _json(science.parse_quantity(text).to_dict())


@server.tool()
@safe
def convert_unit(value: float, from_unit: str, to_unit: str) -> str:
    """Convert a value between two units of the same dimension.

    convert_unit(5, "mg", "g") -> 0.005 g. Temperature is handled with its
    offset, so 37 °C -> 310.15 K. Deterministic and offline.
    """
    return _json(science.convert(value, from_unit, to_unit))


@server.tool()
@safe
def parse_scientific(text: str) -> str:
    """Parse scientific notation in any common form.

    "3.2 × 10^5", "3.2e5", "3.2E+05" and "3.2 x 10^5" all give 320000.
    Deterministic and offline.
    """
    return _json(science.parse_scientific(text))


@server.tool()
@safe
def parse_citation(text: str) -> str:
    """Extract citation identifiers from a reference string.

    Finds DOI, arXiv, PMID and ISBN. Use to validate a bibliography or to
    resolve references before an agent cites them. Deterministic and offline.
    """
    return _json(science.parse_citation(text))


@server.tool()
@safe
def parse_statistic(text: str) -> str:
    """Extract statistical notation: p-values, confidence intervals, sample size.

    "p < 0.05, 95% CI [1.2, 3.4], n = 120" -> all three, structured.
    Deterministic and offline.
    """
    return _json(science.parse_statistic(text))


@server.tool()
@safe
def parse_chemical(text: str) -> str:
    """Parse a chemical formula into its composition and molecular weight.

    "C6H12O6" -> C 6, H 12, O 6, 180.156 g/mol. Deterministic and offline.
    """
    return _json(science.parse_chemical(text))


def main() -> None:
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
