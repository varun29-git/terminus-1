# indic-mcp

<!-- mcp-name: io.github.varun29-git/indic-mcp -->

**The missing standard library for Indic text.**

Every language ecosystem has one: Unicode normalisation, collation, number
formatting, PII detection. Indic languages don't. So Indian products ship with
`100,000` instead of `1,00,000`, Aadhaar numbers that slip past every regex
because they're written in Devanagari, and Hindi translations that silently
drop a `{name}` placeholder.

`indic-mcp` gives an AI agent that missing layer. **Twenty-five tools, eight
Indian languages, and only two of them need a model.**

```
$ detect_pii "Aadhaar २३४५ ६७८९ ०१२४, PAN ABCDE1234F, +91 98765 43210"

aadhaar  २३४५ ६७८९ ०१२४   valid (Verhoeff)
pan      ABCDE1234F
phone    +91 98765 43210
```

```
$ validate_locale en.json hi.json

error    placeholder_missing    checkout.greeting   {name} dropped
error    html_tag_mismatch      checkout.terms      <b> lost in translation
error    script_mismatch        checkout.support    English text in a Hindi file
warning  length_overflow        checkout.pay        2.4x base length
warning  inconsistent_translation checkout.save     'Save' rendered two ways
```

---

## Why this exists

India has 22 scheduled languages and roughly 600 million people who use a
non-English language daily. Almost none of the software they use is tested in
their language, and the tooling gap is the reason.

The gap is not translation. Machine translation is solved well enough. The gap
is everything *around* it: the text primitives, the compliance checks, the
structural validation, the data extraction. Those are what make a product
actually work in Hindi rather than merely display Hindi.

## The design principle

**A validator that hallucinates is worse than no validator.**

| Layer | Does | Runs |
|---|---|---|
| **Deterministic** (23 tools) | detection, transliteration, validation, linting, PII, numbers, addresses, normalisation | offline, instant, reproducible |
| **Model** (2 tools) | translation, transcreation | needs an endpoint |

Everything checkable is checked by code. The model is only asked to *generate*,
never to *judge*. That is why a diagnostic here is either a real defect or a
documented heuristic — never a guess.

## Install

```bash
# from source, works today
uvx --from git+https://github.com/varun29-git/terminus-1 indic-mcp

# or
git clone https://github.com/varun29-git/terminus-1
cd terminus-1/integrations/mcp && pip install -e .
```

Once published to PyPI, `uvx indic-mcp` will be the one-liner.

Twenty-three tools work immediately. For `translate` and `transcreate`, point it at
any OpenAI-compatible server:

```bash
ollama serve                                    # default endpoint
export TERMINUS_BASE_URL=http://localhost:11434/v1
export TERMINUS_MODEL=varundaiyame/terminus-1
```

## Wire it into your agent

**Claude Desktop** — `~/Library/Application Support/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "indic": {
      "command": "uvx",
      "args": ["indic-mcp"],
      "env": { "TERMINUS_BASE_URL": "http://localhost:11434/v1" }
    }
  }
}
```

**Claude Code**

```bash
claude mcp add indic -- uvx indic-mcp
```

**Cursor** — `~/.cursor/mcp.json`

```json
{ "mcpServers": { "indic": { "command": "uvx", "args": ["indic-mcp"] } } }
```

**VS Code** — `.vscode/mcp.json`

```json
{ "servers": { "indic": { "type": "stdio", "command": "uvx", "args": ["indic-mcp"] } } }
```

**Cline / Roo Code** — MCP Servers → Add → command `uvx`, args `indic-mcp`.

---

## Use cases

### Compliance — DPDP Act 2023

India's data protection law requires knowing where personal data lives. Indian
identifiers are written in Indic scripts as often as Latin, and no regex
catches `२३४५ ६७८९ ०१२४`.

```
detect_pii   → Aadhaar (Verhoeff-checked), PAN, GSTIN, IFSC, UPI,
               phone, vehicle, email, card (Luhn-checked)
redact_pii   → typed placeholders, so you can log categories without values
```

### E-commerce and logistics

Indian addresses have no field delimiters and Indian names don't follow
First/Last. Both are parsed heuristically, and the tool reports what it could
not place rather than inventing structure.

```
parse_address "Flat 4B, Sunrise Apts, Near Andheri Station, Andheri West, Mumbai 400058"
  → pincode 400058 · city Mumbai · state Maharashtra
    landmark Andheri Station · building Flat 4B, Sunrise Apts · area Andheri West
```

### Localisation

The original use case, and still the deepest.

```
audit_locales        inventory locale files, report coverage per language
validate_locale      12 diagnostic codes against a base locale
check_consistency    the same English string rendered two different ways
lint_i18n            "Hello " + name, toLocaleDateString(), hardcoded ₹
```

### Search and deduplication

The same Hindi word can be encoded several ways and they do not compare equal.

```
normalize_text   fix precomposed nukta, strip zero-width joiners, collapse space
transliterate    Devanagari ↔ Latin, ISO 15919 (नमस्ते ↔ namaste)
slugify          ASCII slug for URLs (भारत → bharata)
```

### Money and numbers

Western grouping reads as a bug to an Indian user.

```
format_number 1234567 --style indian    → 12,34,567
format_number 1234567 --style currency  → ₹12,34,567
format_number 1234567 --style spoken    → 12.35 lakh
convert_digits १२३ --to ascii           → 123
parse_currency "₹1.5 लाख"               → 150000
```

### Dates

Indian dates are day-first, and `03/04/2026` is genuinely ambiguous. The
parser reads day-first and **flags the ambiguity** rather than guessing
silently — the bug that swaps day and month ships for years.

```
parse_date "१५ मार्च २०२६"   → 2026-03-15
parse_date "15-3-26"        → 2026-03-15
parse_date "03/04/2026"     → 2026-04-03, ambiguous: true
```

### Identity and logistics

```
normalize_phone "+91 98765 43210"  → +919876543210
parse_vehicle   "MH12AB1234"       → MH · Maharashtra · RTO 12 · AB · 1234
parse_vehicle   "21BH1234AB"       → Bharat series, year 2021
```

### Testing

Most i18n test suites use "John Doe" translated into the target script, which
tests nothing: wrong length, wrong phonology, wrong name distribution.

```
generate_test_data ta full_name 5   → கார்த்திக் கிருஷ்ணன், பிரியா நடராஜன், …
```

### Translation memory

Before writing a new string, check whether a near-identical one already exists.
Reusing it is what keeps a product's voice consistent.

```
find_similar "Save changes" --candidates "Save\nSave changes now\nCancel"
  → Save changes now (0.857) · Save (0.5)

extract_glossary en.json hi.json
  → save ×2 · "Save → सहेजें", "Save and close → सहेजें और बंद करें"
```

---

## Tools

### see — understand the text

| Tool | What it does |
|---|---|
| `detect_language` | script, candidate languages, code-mixing ratio |
| `transliterate` | Devanagari ↔ Latin, ISO 15919 |
| `slugify` | ASCII slug from Indic text |

### say — produce text *(needs a model)*

| Tool | What it does |
|---|---|
| `translate` | UI strings, with register and glossary control |
| `transcreate` | rewrite for an Indian audience, not literal translation |

### ship — localise a project

| Tool | What it does |
|---|---|
| `audit_locales` | inventory locale files, report coverage and gaps |
| `validate_locale` | **the core tool** — full diagnostics against a base locale |
| `check_string` | diagnostics for one string, optionally against its source |
| `check_consistency` | find source strings translated two different ways |

### catch — find bugs before users do

| Tool | What it does |
|---|---|
| `lint_i18n` | source-code anti-patterns |
| `generate_test_data` | realistic names, addresses, phones per locale |
| `list_locales` | supported locales with currency and date order |

### data — Indian identifiers and text primitives

| Tool | What it does |
|---|---|
| `detect_pii` | Aadhaar, PAN, GSTIN, IFSC, UPI, phone, vehicle, email, card |
| `redact_pii` | replace PII with typed placeholders |
| `format_number` | lakh/crore grouping, currency, spoken form |
| `convert_digits` | ASCII ↔ Devanagari, Bengali, Tamil, Telugu, Kannada, Malayalam, Gujarati |
| `normalize_text` | nukta, zero-width, whitespace, digit normalisation |
| `parse_address` | unstructured Indian address → fields |
| `parse_date` | Indian dates in eight scripts → ISO, with ambiguity flagged |
| `parse_currency` | "₹1.5 लाख" → 150000 |
| `normalize_phone` | Indian mobile → E.164 |
| `parse_vehicle` | registration → state, RTO, series, number |
| `text_stats` | characters, words, sentences, reading time, script mix |
| `find_similar` | translation-memory lookup against existing strings |
| `extract_glossary` | recurring source terms, with current renderings |

## What `validate_locale` catches

| Code | Severity | Meaning |
|---|---|---|
| `placeholder_missing` | error | `{name}` present in base, absent in target |
| `placeholder_extra` | error | placeholder invented in target |
| `plural_missing_other` | error | ICU plural lost its required `other` branch |
| `script_mismatch` | error | Hindi file containing mostly Latin text |
| `html_tag_mismatch` | error | `<b>` lost or added in translation |
| `empty_value` | error | key present but blank |
| `missing_key` | error | key absent from target |
| `length_overflow` | warning/error | target far longer than base; UI will break |
| `untranslated` | warning | value identical to English |
| `inconsistent_translation` | warning | same source rendered two ways |
| `plural_category_missing` | warning | base uses a category the target lacks |
| `script_mixed` | warning | unexpected script mixed into the value |
| `extra_key` | info | key in target that base does not have |

Placeholders are extracted across every common style: `{name}`, `{{name}}`,
`%s`, `%1$s`, `%(name)s`, `${name}`. ICU keywords are excluded from script
analysis, so a correct plural never reports a false mismatch.

## Formats

JSON, YAML, Java `.properties`, gettext `.po`, iOS `.strings`, Flutter `.arb`.
Nested keys are flattened to dotted paths and rebuilt on write.

## What this is not

- **Not a translation service.** `translate` is a draft generator. Run
  `validate_locale` after it, and have a human review anything customer-facing.
- **Not a grammar checker.** It checks structure — placeholders, plurals,
  scripts, tags, length — not whether the Hindi reads well.
- **Not a geocoder.** `parse_address` extracts fields heuristically; it does
  not validate that an address exists.

## Two tools were removed, on purpose

An earlier build shipped `explain` (describe a string's register and nuance)
and `roundtrip_check` (translate to English and back, score the drift). Both
were cut after testing against the real model:

| Tool | What happened | Why it is gone |
|---|---|---|
| `explain` | asked to analyse `आप कैसे हैं?`, the model **answered** it ("मैं ठीक हूँ, धन्यवाद") | a 1.7B model cannot reliably do meta-linguistic analysis |
| `roundtrip_check` | asked to back-translate `सहेजें`, the model hallucinated ("मैं एक AI सहायक हूँ…") | Indic→English is this model's weakest direction |

A tool that returns confident nonsense is worse than no tool. `check_consistency`
replaced `roundtrip_check`: deterministic, no model, and it catches a defect
that actually ships.

## Known limits

- `translate` and `transcreate` are only as good as a 1.7B model. Reliable for
  short UI labels, unreliable for long prose. The placeholder guard retries
  when a `{name}` is lost, but it cannot judge fluency.
- `lint_i18n` is regex-based, not an AST. Tuned to avoid noise, so it will miss
  some cases rather than cry wolf.
- `length_overflow` compares character counts, not rendered width. A proxy for
  UI overflow, not a measurement.
- `parse_address` covers the top metros and state capitals. It will not place a
  village.
- Aadhaar detection requires a valid Verhoeff checksum, so a mistyped number is
  not reported. That is deliberate: it removes almost all false positives.

## Tests

```bash
pip install -e ".[dev]"
pytest -q            # 126 tests, no network
python tests/e2e.py  # drives the server through a real MCP client
```

## License

MIT.
