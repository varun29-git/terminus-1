"""Unit tests for the deterministic core. No model, no network."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from indic_mcp import lint, locales, scripts, testdata, validate  # noqa: E402


# ---------------------------------------------------------------------------
# scripts
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("word", [
    "नमस्ते", "भारत", "हिन्दी", "तमिल", "धन्यवाद", "मराठी",
    "शुक्रिया", "पुस्तक", "कैसे", "कौन", "दिल्ली", "मुंबई",
])
def test_devanagari_roundtrip(word):
    assert scripts.devanagari(scripts.romanize(word)) == word


def test_romanize_known_values():
    assert scripts.romanize("नमस्ते") == "namaste"
    assert scripts.romanize("भारत") == "bhārata"
    assert scripts.romanize("हिन्दी") == "hindī"


def test_virama_suppresses_inherent_vowel():
    # क् is a bare consonant, क is consonant + inherent 'a'
    assert scripts.romanize("क्") == "k"
    assert scripts.romanize("क") == "ka"


def test_detect_scripts():
    assert scripts.detect("नमस्ते")["script"] == "devanagari"
    assert scripts.detect("வணக்கம்")["script"] == "tamil"
    assert scripts.detect("ನಮಸ್ಕಾರ")["script"] == "kannada"
    assert scripts.detect("നമസ്കാരം")["script"] == "malayalam"
    assert scripts.detect("নমস্কার")["script"] == "bengali"
    assert scripts.detect("નમસ્તે")["script"] == "gujarati"
    assert scripts.detect("నమస్కారం")["script"] == "telugu"


def test_detect_code_mixing():
    d = scripts.detect("Hello दुनिया")
    assert d["mixed"] is True
    assert d["ratios"]["latin"] > 0


def test_slugify():
    assert scripts.slugify("भारत") == "bharata"
    assert scripts.slugify("नमस्ते दुनिया") == "namaste-duniya"


# ---------------------------------------------------------------------------
# placeholders
# ---------------------------------------------------------------------------

def test_extract_placeholders_all_styles():
    got = validate.extract_placeholders(
        "Hi {name}, {{count}} items, %s, %(user)s, ${total}"
    )
    assert {"name", "count", "%s", "user", "total"} <= got


def test_extract_placeholders_ignores_icu_keywords():
    got = validate.extract_placeholders("{count, plural, one{# item} other{# items}}")
    assert got == {"count"}


def test_extract_plural_categories():
    got = validate.extract_plural_categories("{count, plural, one{# a} other{# b}}")
    assert got == {"one", "other"}


# ---------------------------------------------------------------------------
# validation
# ---------------------------------------------------------------------------

def _codes(diags):
    return {d.code for d in diags}


def test_missing_placeholder_is_error():
    d = validate.validate_pair({"k": "Hello {name}"}, {"k": "नमस्ते"}, "hi")
    assert "placeholder_missing" in _codes(d)


def test_extra_placeholder_is_error():
    d = validate.validate_pair({"k": "Hello"}, {"k": "नमस्ते {name}"}, "hi")
    assert "placeholder_extra" in _codes(d)


def test_script_mismatch():
    d = validate.validate_pair({"k": "Save"}, {"k": "Save"}, "hi")
    assert "script_mismatch" in _codes(d)


def test_script_check_ignores_icu_keywords():
    base = {"k": "{count, plural, one{# item} other{# items}}"}
    target = {"k": "{count, plural, one{# वस्तु} other{# वस्तुएँ}}"}
    d = validate.validate_pair(base, target, "hi")
    assert "script_mismatch" not in _codes(d)


def test_html_tag_mismatch():
    d = validate.validate_pair({"k": "Read the <b>terms</b>"}, {"k": "शर्तें पढ़ें"}, "hi")
    assert "html_tag_mismatch" in _codes(d)


def test_length_overflow():
    base = {"k": "Save"}
    target = {"k": "இந்த சரத்து மிகவும் நீளமானது மற்றும் UI இல் பொருந்தாது"}
    d = validate.validate_pair(base, target, "ta")
    assert "length_overflow" in _codes(d)


def test_untranslated():
    d = validate.validate_pair({"k": "Contact support"}, {"k": "Contact support"}, "hi")
    assert "untranslated" in _codes(d)


def test_identical_short_strings_not_flagged():
    d = validate.validate_pair({"k": "OK"}, {"k": "OK"}, "hi")
    assert "untranslated" not in _codes(d)


def test_missing_and_extra_keys():
    d = validate.validate_pair({"a": "x", "b": "y"}, {"a": "z", "c": "w"}, "hi")
    codes = _codes(d)
    assert "missing_key" in codes
    assert "extra_key" in codes


def test_empty_value():
    d = validate.validate_pair({"k": "Hello"}, {"k": "   "}, "hi")
    assert "empty_value" in _codes(d)


def test_plural_missing_other():
    base = {"k": "{count, plural, one{# item} other{# items}}"}
    target = {"k": "{count, plural, one{# वस्तु}}"}
    d = validate.validate_pair(base, target, "hi")
    assert "plural_missing_other" in _codes(d)


def test_clean_translation_has_no_errors():
    base = {"k": "Hello, {name}!"}
    target = {"k": "नमस्ते, {name}!"}
    d = validate.validate_pair(base, target, "hi")
    assert not [x for x in d if x.severity == "error"]


# ---------------------------------------------------------------------------
# locales
# ---------------------------------------------------------------------------

def test_flatten_unflatten_roundtrip():
    nested = {"a": {"b": "1", "c": {"d": "2"}}, "e": "3"}
    flat = locales.flatten(nested)
    assert flat == {"a.b": "1", "a.c.d": "2", "e": "3"}
    assert locales.unflatten(flat) == nested


def test_guess_locale_code():
    assert locales.guess_locale_code("hi.json") == "hi"
    assert locales.guess_locale_code("en-US.json") == "en"
    assert locales.guess_locale_code("messages_ta.properties") == "ta"


def test_load_json_locale(tmp_path):
    p = tmp_path / "hi.json"
    p.write_text('{"a": {"b": "नमस्ते"}}', encoding="utf-8")
    assert locales.load_locale(p) == {"a.b": "नमस्ते"}


def test_load_properties_locale(tmp_path):
    p = tmp_path / "hi.properties"
    p.write_text("a.b=नमस्ते\n# comment\nc=ok\n", encoding="utf-8")
    assert locales.load_locale(p) == {"a.b": "नमस्ते", "c": "ok"}


# ---------------------------------------------------------------------------
# lint
# ---------------------------------------------------------------------------

def test_lint_detects_concat_and_locale_less_formatting(tmp_path):
    f = tmp_path / "a.tsx"
    f.write_text(
        'const s = "Hello " + name;\n'
        "const d = new Date().toLocaleDateString();\n"
        "const n = total.toLocaleString();\n",
        encoding="utf-8",
    )
    codes = {x.code for x in lint.lint_tree(tmp_path)}
    assert "string_concat" in codes
    assert "locale_less_date" in codes
    assert "locale_less_number" in codes


def test_lint_skips_comments(tmp_path):
    f = tmp_path / "a.ts"
    f.write_text('// const s = "Hello " + name;\n', encoding="utf-8")
    assert lint.lint_tree(tmp_path) == []


# ---------------------------------------------------------------------------
# testdata
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("locale", ["hi", "bn", "ta", "te", "kn", "ml", "mr", "gu", "en"])
def test_testdata_generates(locale):
    vals = testdata.generate(locale, "full_name", 3, seed=1)
    assert len(vals) == 3
    assert all(v.strip() for v in vals)


def test_testdata_is_deterministic():
    a = testdata.generate("ta", "full_name", 5, seed=42)
    b = testdata.generate("ta", "full_name", 5, seed=42)
    assert a == b


def test_testdata_rejects_unknown_locale():
    with pytest.raises(ValueError):
        testdata.generate("xx", "name", 1)
