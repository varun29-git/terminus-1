"""indic-mcp — the Indic language layer for AI agents.

Twelve tools in four groups:

  see    detect_language, transliterate, slugify
  say    translate, transcreate, explain
  ship   audit_locales, validate_locale, check_string
  catch  lint_i18n, roundtrip_check, generate_test_data

Everything in `see`, `ship` and `catch` is deterministic and runs offline.
Only `say` needs a model, and it says so when one is not running.
"""
from __future__ import annotations

import json
from pathlib import Path

from mcp.server.mcpserver import MCPServer

from . import lint, locales, scripts, testdata, validate
from .backend import ModelUnavailable, get_backend

server = MCPServer(
    name="indic-mcp",
    version="0.1.0",
    instructions=(
        "Indic language layer for coding agents. Use these tools whenever a task "
        "involves Hindi, Bengali, Tamil, Telugu, Kannada, Malayalam, Marathi or "
        "Gujarati text, or when localising an application. "
        "validate_locale and lint_i18n are deterministic and should be run after "
        "any localisation change; they catch dropped placeholders, broken ICU "
        "plurals, script mismatches and UI overflow before a user sees them."
    ),
)


def _json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# see
# ---------------------------------------------------------------------------

@server.tool()
def detect_language(text: str) -> str:
    """Identify the script and candidate languages of a string.

    Deterministic and offline. Reports the dominant script, the languages that
    use it, and whether the string is code-mixed (e.g. Hinglish).

    Example: detect_language("नमस्ते दुनिया") -> script devanagari, languages [hi, mr]
    """
    return _json(scripts.detect(text))


@server.tool()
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
def slugify(text: str) -> str:
    """Turn Indic text into an ASCII slug suitable for URLs and filenames.

    Example: slugify("भारत") -> "bharata". Deterministic and offline.
    """
    return scripts.slugify(text)


# ---------------------------------------------------------------------------
# say  (needs a model)
# ---------------------------------------------------------------------------

@server.tool()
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


@server.tool()
def explain(text: str, locale: str) -> str:
    """Explain the register, formality and cultural nuance of an Indic string.

    Use when deciding between formal and casual address, or when a translation
    feels off but you cannot say why. Needs a running model endpoint.
    """
    try:
        return get_backend().explain(text, locale)
    except ModelUnavailable as exc:
        return f"error: {exc}"


# ---------------------------------------------------------------------------
# ship
# ---------------------------------------------------------------------------

@server.tool()
def audit_locales(path: str) -> str:
    """Inventory the locale files under a directory and report coverage.

    Finds JSON, YAML, .properties, .po and .strings files, groups them by
    directory, guesses each locale code, and reports key counts plus how many
    keys each translation is missing relative to the base locale.

    Deterministic and offline. Run this first when asked to localise a project.
    """
    root = Path(path)
    if not root.exists():
        return f"error: path not found: {path}"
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
        base = locales.load_locale(base_path)
        target = locales.load_locale(target_path)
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
def lint_i18n(path: str) -> str:
    """Scan source code for localisation anti-patterns.

    Finds string concatenation of translatable text, locale-less date and
    number formatting, hardcoded date shapes and currency symbols, and literal
    UI text that never reaches the translation layer.

    Deterministic and offline. Heuristic, not a compiler: each finding names
    the pattern it matched so you can judge it in one glance.
    """
    try:
        findings = lint.lint_tree(path)
    except FileNotFoundError as exc:
        return f"error: {exc}"
    return _json({
        "path": path,
        "summary": lint.summarize(findings),
        "findings": [f.to_dict() for f in findings[:200]],
    })


@server.tool()
def roundtrip_check(text: str, locale: str) -> str:
    """Translate to English and back, then score how much meaning survived.

    A cheap quality gate for machine translation: if the round trip drifts far
    from the original, the translation is suspect. Needs a running model
    endpoint.
    """
    try:
        back = get_backend().back_translate(text, locale)
    except ModelUnavailable as exc:
        return f"error: {exc}"

    def tokens(s: str) -> set[str]:
        return {w for w in "".join(c.lower() if c.isalnum() else " " for c in s).split() if len(w) > 2}

    a, b = tokens(text), tokens(back)
    overlap = len(a & b) / max(len(a | b), 1)
    return _json({
        "locale": locale,
        "original": text,
        "back_translation": back,
        "token_overlap": round(overlap, 3),
        "verdict": "ok" if overlap >= 0.5 else "drift",
    })


@server.tool()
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
def list_locales() -> str:
    """List the locales this server supports, with currency and date order."""
    return _json({"locales": testdata.locales()})


def main() -> None:
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
