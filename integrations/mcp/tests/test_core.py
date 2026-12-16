"""Unit tests for the deterministic core. No model, no network."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from textproof import lint, locales, scripts, testdata, validate  # noqa: E402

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
# consistency
# ---------------------------------------------------------------------------

def test_consistency_flags_divergent_rendering():
    base = {"a.save": "Save", "b.save": "Save"}
    target = {"a.save": "सहेजें", "b.save": "बचाएं"}
    d = validate.check_consistency(base, target)
    assert len(d) == 1
    assert d[0].code == "inconsistent_translation"


def test_consistency_passes_when_identical():
    base = {"a.save": "Save", "b.save": "Save"}
    target = {"a.save": "सहेजें", "b.save": "सहेजें"}
    assert validate.check_consistency(base, target) == []


def test_consistency_ignores_unique_strings():
    base = {"a": "Save", "b": "Cancel"}
    target = {"a": "सहेजें", "b": "रद्द करें"}
    assert validate.check_consistency(base, target) == []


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


# ---------------------------------------------------------------------------
# backend output guards (pure, no model needed)
# ---------------------------------------------------------------------------

from textproof.backend import Backend, _clean, _strip_html  # noqa: E402

B = Backend()


def test_guard_rejects_echo():
    assert B._looks_wrong("Save", "Save", "hi") is True


def test_guard_rejects_lost_placeholder():
    assert B._looks_wrong("Hello, {name}!", "नमस्ते!", "hi") is True


def test_guard_rejects_wrong_script():
    # English words for a Hindi target is a failure even if not an echo.
    assert B._looks_wrong("Get 50% off", "Get 50% off today — great offer!", "hi") is True


def test_guard_rejects_runaway_explanation():
    long_out = "यह " * 200
    assert B._looks_wrong("Save", long_out, "hi") is True


def test_guard_accepts_good_translation():
    assert B._looks_wrong("Hello, {name}!", "नमस्ते, {name}!", "hi") is False


def test_guard_accepts_english_target():
    assert B._looks_wrong("Save", "Save", "en") is False


def test_clean_strips_quotes_and_prefix():
    assert _clean('"नमस्ते"') == "नमस्ते"
    assert _clean("Translation: नमस्ते") == "नमस्ते"


def test_strip_html():
    assert _strip_html("<strong>आज</strong>") == "आज"


# ---------------------------------------------------------------------------
# numbers
# ---------------------------------------------------------------------------

from textproof import numbers  # noqa: E402


@pytest.mark.parametrize("value,expected", [
    (1000, "1,000"),
    (100000, "1,00,000"),
    (1000000, "10,00,000"),
    (10000000, "1,00,00,000"),
    (1234567, "12,34,567"),
    (999, "999"),
    (-100000, "-1,00,000"),
])
def test_format_indian(value, expected):
    assert numbers.format_indian(value) == expected


def test_format_indian_decimals():
    assert numbers.format_indian(1234567.5, decimals=1) == "12,34,567.5"


def test_parse_indian_roundtrip():
    assert numbers.parse_indian("12,34,567") == 1234567


def test_spell_indian():
    assert numbers.spell_indian(100000) == "1 lakh"
    assert numbers.spell_indian(2500000) == "25 lakh"
    assert numbers.spell_indian(10000000) == "1 crore"


def test_digit_conversion_roundtrip():
    assert numbers.to_ascii_digits("१२३") == "123"
    assert numbers.to_indic_digits("123", "devanagari") == "१२३"
    assert numbers.to_indic_digits("123", "tamil") == "௧௨௩"


def test_digit_conversion_preserves_length():
    s = "क्रमांक १२३ है"
    assert len(numbers.to_ascii_digits(s)) == len(s)


# ---------------------------------------------------------------------------
# pii
# ---------------------------------------------------------------------------

from textproof import pii  # noqa: E402

VALID_AADHAAR = "234567890124"


def test_verhoeff():
    assert pii.verhoeff_valid(VALID_AADHAAR) is True
    assert pii.verhoeff_valid("234567890123") is False


def test_detect_aadhaar_latin_and_devanagari():
    latin = pii.detect(f"Aadhaar {VALID_AADHAAR}")
    dev = pii.detect("आधार २३४५ ६७८९ ०१२४")
    assert [m.type for m in latin] == ["aadhaar"]
    assert [m.type for m in dev] == ["aadhaar"]


def test_detect_pan_phone_upi_vehicle():
    text = "PAN ABCDE1234F phone +91 98765 43210 upi a.b@okhdfcbank car MH12AB1234"
    types = {m.type for m in pii.detect(text)}
    assert {"pan", "phone", "upi", "vehicle"} <= types


def test_detect_ignores_plain_numbers():
    assert pii.detect("Order 12345 shipped in 2026") == []


def test_redact_replaces_with_type():
    red, matches = pii.redact("PAN ABCDE1234F")
    assert "ABCDE1234F" not in red
    assert "[PAN]" in red
    assert len(matches) == 1


def test_redact_no_pii_is_identity():
    text = "nothing here"
    red, matches = pii.redact(text)
    assert red == text and matches == []


# ---------------------------------------------------------------------------
# normalize
# ---------------------------------------------------------------------------

from textproof import normalize  # noqa: E402


def test_normalize_nukta_forms_equal():
    precomposed = "\u0958"          # क़ as one codepoint
    decomposed = "\u0915\u093c"     # क + nukta
    assert precomposed != decomposed
    assert normalize.normalize(precomposed) == normalize.normalize(decomposed)


def test_normalize_strips_zero_width():
    assert normalize.normalize("नम\u200dस्ते") == "नमस्ते"


def test_search_key_ignores_digits_script():
    assert normalize.search_key("क्रमांक १२३") == normalize.search_key("क्रमांक 123")


def test_find_issues_reports_problems():
    codes = {i["code"] for i in normalize.find_issues("  \u0958 १२३  ")}
    assert "precomposed_nukta" in codes
    assert "indic_digits" in codes
    assert "outer_whitespace" in codes


def test_same_after_normalisation():
    assert normalize.same("नमस्ते", "नमस्ते") is True


# ---------------------------------------------------------------------------
# address
# ---------------------------------------------------------------------------

from textproof import address  # noqa: E402


def test_parse_address_latin():
    a = address.parse("Flat 4B, Sunrise Apartments, Near Andheri Station, Mumbai 400058")
    assert a.pincode == "400058"
    assert a.city == "Mumbai"
    assert a.state == "Maharashtra"
    assert a.landmark == "Andheri Station"
    assert a.confidence == "high"


def test_parse_address_devanagari():
    a = address.parse("फ्लैट 4बी, अंधेरी स्टेशन के पास, मुंबई 400058")
    assert a.pincode == "400058"
    assert a.city == "Mumbai"


def test_parse_address_missing_pincode():
    a = address.parse("Somewhere in Bengaluru")
    assert a.city == "Bengaluru"
    assert a.pincode is None
    assert "pincode" in address.summarize(a)["missing"]


# ---------------------------------------------------------------------------
# dates
# ---------------------------------------------------------------------------

from textproof import dates  # noqa: E402


@pytest.mark.parametrize("text,expected", [
    ("15 March 2026", "2026-03-15"),
    ("March 15, 2026", "2026-03-15"),
    ("15/03/2026", "2026-03-15"),
    ("2026-03-15", "2026-03-15"),
    ("15-3-26", "2026-03-15"),
    ("१५ मार्च २०२६", "2026-03-15"),
    ("१५/०३/२०२६", "2026-03-15"),
    ("१५ மார்ச் २०२६", "2026-03-15"),
])
def test_parse_date(text, expected):
    assert dates.parse(text).iso == expected


def test_parse_date_ambiguous_is_flagged():
    d = dates.parse("03/04/2026")
    assert d.iso == "2026-04-03"   # day-first, Indian convention
    assert d.ambiguous is True


def test_parse_date_unambiguous_month_first():
    # 25/12/2026 cannot be month-first, so no ambiguity flag.
    d = dates.parse("25/12/2026")
    assert d.iso == "2026-12-25"
    assert d.ambiguous is False


def test_parse_date_relative():
    d = dates.parse("आज")
    assert d.iso is None
    assert "relative" in (d.note or "")


def test_parse_date_none():
    assert dates.parse("no date here").iso is None


def test_to_indian():
    assert dates.to_indian("2026-03-15") == "15/03/2026"


# ---------------------------------------------------------------------------
# identifiers
# ---------------------------------------------------------------------------

from textproof import identifiers  # noqa: E402


@pytest.mark.parametrize("text,expected", [
    ("₹1.5 लाख", 150000.0),
    ("2 crore", 20000000.0),
    ("Rs 45,000", 45000.0),
    ("₹12,34,567", 1234567.0),
    ("1.5 lakh rupees", 150000.0),
    ("₹500", 500.0),
    ("५०० रुपये", 500.0),
])
def test_parse_currency(text, expected):
    assert identifiers.parse_currency(text).amount == expected


def test_parse_currency_none():
    assert identifiers.parse_currency("no money").amount is None


@pytest.mark.parametrize("text", [
    "+91 98765 43210", "09876543210", "9876543210", "+91-98765-43210",
])
def test_normalize_phone(text):
    p = identifiers.normalize_phone(text)
    assert p.e164 == "+919876543210"
    assert p.valid is True


def test_normalize_phone_rejects_invalid():
    assert identifiers.normalize_phone("12345").valid is False
    assert identifiers.normalize_phone("5876543210").valid is False


def test_parse_vehicle_standard():
    v = identifiers.parse_vehicle("MH12AB1234")
    assert (v.state_code, v.state, v.rto, v.series, v.number) == (
        "MH", "Maharashtra", "12", "AB", "1234")
    assert v.valid is True


def test_parse_vehicle_delhi_split_series():
    v = identifiers.parse_vehicle("DL 3C AB 1234")
    assert v.state_code == "DL"
    assert v.rto == "3"
    assert v.number == "1234"


def test_parse_vehicle_bharat_series():
    v = identifiers.parse_vehicle("21BH1234AB")
    assert v.kind == "bharat"
    assert v.number == "1234"


def test_parse_vehicle_unknown_state():
    v = identifiers.parse_vehicle("ZZ01AB1234")
    assert v.valid is False


# ---------------------------------------------------------------------------
# text
# ---------------------------------------------------------------------------

from textproof import text  # noqa: E402


def test_stats_counts():
    s = text.stats("नमस्ते दुनिया। यह एक परीक्षण है।")
    assert s.words == 6
    assert s.sentences == 2
    assert s.script == "devanagari"


def test_stats_strips_danda_from_words():
    s = text.stats("नमस्ते दुनिया।")
    assert not s.longest_word.endswith("।")
    assert s.longest_word in ("नमस्ते", "दुनिया")


def test_stats_script_mix():
    s = text.stats("Hello दुनिया")
    assert s.script_mix["latin"] > 0
    assert s.script_mix["devanagari"] > 0


def test_stats_empty():
    s = text.stats("")
    assert s.words == 0
    assert s.reading_seconds == 0


def test_similar_ranks_closest_first():
    out = text.similar("Save changes", ["Save", "Save changes now", "Cancel"])
    assert out[0].candidate == "Save changes now"
    assert out[0].score > out[-1].score


def test_similar_respects_threshold():
    out = text.similar("Save", ["Completely unrelated sentence"], threshold=0.8)
    assert out == []


def test_similar_ignores_digit_script():
    out = text.similar("क्रमांक 123", ["क्रमांक १२३"], threshold=0.9)
    assert len(out) == 1


def test_extract_glossary_finds_repeated_terms():
    base = {"a": "Save the file", "b": "Save and close", "c": "Cancel"}
    terms = text.extract_glossary(base, min_occurrences=2)
    assert any(t.term == "save" for t in terms)


def test_extract_glossary_skips_stopwords():
    base = {"a": "the file", "b": "the folder"}
    terms = text.extract_glossary(base, min_occurrences=2)
    assert not any(t.term == "the" for t in terms)


def test_extract_glossary_includes_translation():
    base = {"a": "Save the file", "b": "Save and close"}
    target = {"a": "फ़ाइल सहेजें", "b": "सहेजें और बंद करें"}
    terms = text.extract_glossary(base, target, min_occurrences=2)
    save = next(t for t in terms if t.term == "save")
    assert any("सहेजें" in e for e in save.examples)


# ---------------------------------------------------------------------------
# science
# ---------------------------------------------------------------------------

from textproof import science  # noqa: E402


@pytest.mark.parametrize("text,value,unit,dim", [
    ("5 mg/kg", 5.0, "mg/kg", "mass/mass"),
    ("37 °C", 37.0, "°C", "temperature"),
    ("10 μM", 10.0, "μM", "concentration"),
    ("120 mmHg", 120.0, "mmHg", "pressure"),
    ("1.5 kWh", 1.5, "kWh", "energy"),
])
def test_parse_quantity(text, value, unit, dim):
    q = science.parse_quantity(text)
    assert q.value == value
    assert q.unit == unit
    assert q.dimension == dim


def test_parse_quantity_scientific_notation():
    q = science.parse_quantity("3.2 × 10^5 Pa")
    assert q.value == 320000.0
    assert q.unit == "Pa"


def test_parse_quantity_temperature_to_kelvin():
    assert science.parse_quantity("37 °C").si_value == pytest.approx(310.15)


def test_parse_quantity_none():
    assert science.parse_quantity("no numbers here").value is None


@pytest.mark.parametrize("value,frm,to,expected", [
    (5, "mg", "g", 0.005),
    (1.5, "km", "m", 1500.0),
    (1, "kcal", "kJ", 4.184),
    (37, "°C", "K", 310.15),
])
def test_convert_unit(value, frm, to, expected):
    assert science.convert(value, frm, to)["value"] == pytest.approx(expected, rel=1e-6)


def test_convert_unit_rejects_mismatched_dimensions():
    assert "error" in science.convert(1, "kg", "m")


@pytest.mark.parametrize("text,expected", [
    ("3.2 × 10^5", 320000.0),
    ("3.2e5", 320000.0),
    ("3.2E+05", 320000.0),
    ("1.6 x 10^-19", 1.6e-19),
])
def test_parse_scientific(text, expected):
    assert science.parse_scientific(text)["value"] == pytest.approx(expected)


def test_parse_citation():
    out = science.parse_citation(
        "doi:10.1038/s41586-020-2649-2 arXiv:2103.00020v2 PMID: 12345678")
    kinds = {i["type"] for i in out["identifiers"]}
    assert {"doi", "arxiv", "pmid"} <= kinds


def test_parse_statistic():
    out = science.parse_statistic("p < 0.05, 95% CI [1.2, 3.4], n = 120")
    assert out["p_values"][0]["value"] == 0.05
    assert out["confidence_intervals"][0]["lower"] == 1.2
    assert out["sample_sizes"] == [120]


@pytest.mark.parametrize("formula,mw", [
    ("H2O", 18.015),
    ("C6H12O6", 180.156),
    ("NaCl", 58.44),
])
def test_parse_chemical(formula, mw):
    out = science.parse_chemical(formula)
    assert out["formula"] == formula
    assert out["molecular_weight"] == pytest.approx(mw, abs=0.01)


def test_parse_chemical_composition():
    out = science.parse_chemical("C6H12O6")
    assert out["composition"] == {"C": 6, "H": 12, "O": 6}


# ---------------------------------------------------------------------------
# guards
# ---------------------------------------------------------------------------

import time  # noqa: E402

from textproof import guard  # noqa: E402


def test_check_text_accepts_normal():
    assert guard.check_text("hello") == "hello"


def test_check_text_rejects_oversize():
    with pytest.raises(guard.GuardError):
        guard.check_text("x" * (guard.MAX_TEXT + 1))


def test_check_text_rejects_non_string():
    with pytest.raises(guard.GuardError):
        guard.check_text(123)  # type: ignore[arg-type]


def test_check_path_rejects_outside_cwd():
    with pytest.raises(guard.GuardError):
        guard.check_path("/etc")


def test_check_path_rejects_ssh():
    with pytest.raises(guard.GuardError):
        guard.check_path("~/.ssh/id_rsa", must_exist=False)


def test_check_path_rejects_env_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text("SECRET=1")
    with pytest.raises(guard.GuardError):
        guard.check_path(str(tmp_path / ".env"))


def test_check_path_accepts_inside_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    f = tmp_path / "hi.json"
    f.write_text("{}")
    assert guard.check_path(str(f)) == f.resolve()


# ---------------------------------------------------------------------------
# performance regressions
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("payload", [
    "क" * 50_000,
    "x" * 50_000,
    "a" * 20_000 + "!",
    "1" * 50_000,
])
def test_date_parse_is_not_quadratic(payload):
    """Regression: an unbounded month-name run made this O(n^2) at 62s."""
    start = time.perf_counter()
    dates.parse(payload)
    assert time.perf_counter() - start < 1.0


@pytest.mark.parametrize("payload", ["क" * 50_000, "x" * 50_000, "1" * 50_000])
def test_quantity_parse_is_bounded(payload):
    start = time.perf_counter()
    science.parse_quantity(payload)
    assert time.perf_counter() - start < 1.0


# ---------------------------------------------------------------------------
# no-crash sweep
# ---------------------------------------------------------------------------

ADVERSARIAL = [
    "", "   ", "\n\n", "a\x00b", "a\ud800b", "\u202eabc\u202c",
    "\u0301\u0302", "🙏🏽 नमस्ते 🎉", "Hello नमस्ते வணக்கம் 안녕",
    "12345678901234567890", "!@#$%^&*()", '{"a":{"b":"c"}}',
    "{" * 200 + "}" * 200, "x" * 5_000,
]

ALL_PARSERS = [
    scripts.detect, scripts.romanize, scripts.slugify,
    validate.extract_placeholders, pii.detect, pii.redact,
    normalize.normalize, normalize.search_key, address.parse,
    dates.parse, identifiers.parse_currency, identifiers.normalize_phone,
    identifiers.parse_vehicle, text.stats, science.parse_quantity,
    science.parse_scientific, science.parse_citation,
    science.parse_statistic, science.parse_chemical,
]


@pytest.mark.parametrize("payload", ADVERSARIAL)
def test_no_parser_raises(payload):
    for fn in ALL_PARSERS:
        fn(payload)  # must not raise


# ---------------------------------------------------------------------------
# reference values (IUPAC / NIST)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("formula,mw", [
    ("H2O", 18.015), ("CO2", 44.009), ("NH3", 17.031), ("CH4", 16.043),
    ("C6H12O6", 180.156), ("NaCl", 58.44), ("H2SO4", 98.079),
    ("CaCO3", 100.086), ("C2H5OH", 46.068), ("C8H9NO2", 151.163),
])
def test_molecular_weight_matches_iupac(formula, mw):
    assert science.parse_chemical(formula)["molecular_weight"] == pytest.approx(mw, abs=0.01)


@pytest.mark.parametrize("value,frm,to,expected", [
    (1, "km", "m", 1000.0),
    (1, "mi", "m", 1609.344),
    (1, "atm", "Pa", 101325.0),
    (1, "cal", "J", 4.184),
    (1, "lb", "kg", 0.45359237),
    (1, "in", "cm", 2.54),
    (1, "kWh", "J", 3.6e6),
    (1, "bar", "Pa", 1e5),
])
def test_unit_conversion_matches_nist(value, frm, to, expected):
    assert science.convert(value, frm, to)["value"] == pytest.approx(expected, rel=1e-9)


@pytest.mark.parametrize("value,expected", [
    (1000, "1,000"), (100000, "1,00,000"), (1000000, "10,00,000"),
    (10000000, "1,00,00,000"), (123456789, "12,34,56,789"),
])
def test_indian_grouping_reference(value, expected):
    assert numbers.format_indian(value) == expected
