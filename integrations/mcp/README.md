# textproof

<!-- mcp-name: io.github.varun29-git/textproof -->

**Deterministic text intelligence for AI agents.**

An agent can write your methods section. It cannot reliably tell you that
`5 mg/kg` and `5000 μg/kg` are the same quantity, that a DOI is malformed,
that a reported p-value is impossible, or that your Hindi translation dropped
a `{name}` placeholder.

`textproof` gives it that. **Thirty-one tools, six domains, and only two of
them need a model.**

```
$ parse_quantity "3.2 × 10^5 Pa"
  value 320000 · unit Pa · dimension pressure · SI 320000 Pa

$ convert_unit 37 °C → K
  310.15 K

$ parse_statistic "p < 0.05, 95% CI [1.2, 3.4], n = 120"
  p < 0.05 · CI 95% [1.2, 3.4] · n = 120

$ parse_chemical C6H12O6
  C 6 · H 12 · O 6 · 180.156 g/mol
```

```
$ detect_pii "Aadhaar २३४५ ६७८९ ०१२४, PAN ABCDE1234F, +91 98765 43210"
  aadhaar २३४५ ६७८९ ०१२४ (Verhoeff valid) · pan ABCDE1234F · phone +91 98765 43210
```

---

## Why this exists

Language models are excellent at generating text and unreliable at *checking*
it. They will confidently tell you a unit conversion is right, a citation is
valid, or a translation preserved its placeholders — and be wrong.

That is fine for prose. It is not fine for a methods section, a compliance
audit, or a shipped localisation.

`textproof` moves every checkable operation out of the model and into code.
The model is only asked to *generate*, never to *judge*.

## The design principle

**A validator that hallucinates is worse than no validator.**

| Layer | Does | Runs |
|---|---|---|
| **Deterministic** (29 tools) | parsing, conversion, validation, extraction | offline, instant, reproducible |
| **Model** (2 tools) | translation, transcreation | needs an endpoint |

## Install

```bash
# from source, works today
uvx --from git+https://github.com/varun29-git/terminus-1 textproof

# or
git clone https://github.com/varun29-git/terminus-1
cd terminus-1/integrations/mcp && pip install -e .
```

Once published to PyPI, `uvx textproof` will be the one-liner.

Twenty-nine tools work immediately. For `translate` and `transcreate`, point
it at any OpenAI-compatible server:

```bash
ollama serve                                    # default endpoint; leave running in a separate terminal
ollama pull hf.co/compactintelligence-ai/Terminus-1-GGUF:Q4_K_M
export TERMINUS_BASE_URL=http://localhost:11434/v1
export TERMINUS_MODEL=hf.co/compactintelligence-ai/Terminus-1-GGUF:Q4_K_M
```

## Wire it into your agent

**Claude Desktop** — `~/Library/Application Support/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "textproof": {
      "command": "uvx",
      "args": ["textproof"],
      "env": { "TERMINUS_BASE_URL": "http://localhost:11434/v1" }
    }
  }
}
```

**Claude Code**

```bash
claude mcp add textproof -- uvx textproof
```

**Cursor** — `~/.cursor/mcp.json`

```json
{ "mcpServers": { "textproof": { "command": "uvx", "args": ["textproof"] } } }
```

**VS Code** — `.vscode/mcp.json`

```json
{ "servers": { "textproof": { "type": "stdio", "command": "uvx", "args": ["textproof"] } } }
```

**Cline / Roo Code** — MCP Servers → Add → command `uvx`, args `textproof`.

---

## Use cases

### Research and lab work

Units, notation and citations are where an agent's confidence outruns its
accuracy.

```
parse_quantity   "5 mg/kg"          → value 5 · dimension mass/mass
convert_unit     37 °C → K          → 310.15
parse_scientific "1.6 × 10^-19"     → 1.6e-19
parse_citation   "doi:10.1038/…"    → DOI, arXiv, PMID, ISBN
parse_statistic  "p < 0.05, n = 120"→ structured
parse_chemical   "C6H12O6"          → composition + 180.156 g/mol
```

### Compliance — DPDP Act 2023

Indian identifiers are written in Indic scripts as often as Latin, and no
regex catches `२३४५ ६७८९ ०१२४`.

```
detect_pii   → Aadhaar (Verhoeff-checked), PAN, GSTIN, IFSC, UPI,
               phone, vehicle, email, card (Luhn-checked)
redact_pii   → typed placeholders, so you can log categories without values
```

### E-commerce and logistics

Indian addresses have no field delimiters and Indian names don't follow
First/Last.

```
parse_address "Flat 4B, Sunrise Apts, Near Andheri Station, Andheri West, Mumbai 400058"
  → pincode 400058 · city Mumbai · state Maharashtra
    landmark Andheri Station · building Flat 4B, Sunrise Apts · area Andheri West
```

### Localisation

The deepest module, and the one that started this.

```
audit_locales        inventory locale files, report coverage per language
validate_locale      13 diagnostic codes against a base locale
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

### Money, dates and identity

```
format_number 1234567 --style indian    → 12,34,567
parse_currency "₹1.5 लाख"               → 150000
parse_date "१५ मार्च २०२६"              → 2026-03-15
parse_date "03/04/2026"                 → 2026-04-03, ambiguous: true
normalize_phone "+91 98765 43210"       → +919876543210
parse_vehicle "MH12AB1234"              → MH · Maharashtra · RTO 12 · AB · 1234
```

### Translation memory

```
find_similar "Save changes" → "Save changes now" (0.857) · "Save" (0.5)
extract_glossary en.json hi.json → save ×2 · "Save → सहेजें"
```

---

## Tools

### sci — scientific text

| Tool | What it does |
|---|---|
| `parse_quantity` | physical quantity → value, unit, dimension, SI |
| `convert_unit` | convert between units of the same dimension |
| `parse_scientific` | `3.2 × 10^5`, `3.2e5`, `3.2E+05` → 320000 |
| `parse_citation` | DOI, arXiv, PMID, ISBN |
| `parse_statistic` | p-values, confidence intervals, sample size |
| `parse_chemical` | formula → composition and molecular weight |

### data — identifiers and text primitives

| Tool | What it does |
|---|---|
| `detect_pii` | Aadhaar, PAN, GSTIN, IFSC, UPI, phone, vehicle, email, card |
| `redact_pii` | replace PII with typed placeholders |
| `format_number` | lakh/crore grouping, currency, spoken form |
| `convert_digits` | ASCII ↔ Devanagari, Bengali, Tamil, Telugu, Kannada, Malayalam, Gujarati |
| `normalize_text` | nukta, zero-width, whitespace, digit normalisation |
| `parse_address` | unstructured Indian address → fields |
| `parse_date` | Indian dates in eight scripts → ISO, ambiguity flagged |
| `parse_currency` | `₹1.5 लाख` → 150000 |
| `normalize_phone` | Indian mobile → E.164 |
| `parse_vehicle` | registration → state, RTO, series, number |
| `text_stats` | characters, words, sentences, reading time, script mix |
| `find_similar` | translation-memory lookup |
| `extract_glossary` | recurring source terms, with current renderings |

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
- **Not a grammar checker.** It checks structure, not whether the prose reads
  well.
- **Not a geocoder.** `parse_address` extracts fields heuristically; it does
  not validate that an address exists.
- **Not a unit database.** `parse_quantity` covers the units that appear in
  lab and engineering text, not every unit ever defined.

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

## Robustness

An MCP server runs with your permissions and is driven by a model, so it is
built to fail safely rather than to assume good input.

| Guard | Behaviour |
|---|---|
| **Input size** | every string argument is capped at 200,000 characters; over that the tool returns an error instead of stalling |
| **Path confinement** | file-reading tools refuse paths outside the working directory unless `TEXTPROOF_ALLOW_ANY_PATH=1` |
| **Credential refusal** | `.env`, `id_rsa`, `*.pem`, `*.key` and anything under `.ssh`, `.aws`, `.gnupg`, `.kube` is refused regardless of path |
| **File size** | locale files over 8 MB are refused (`TEXTPROOF_MAX_FILE_BYTES`) |
| **No crashes** | every tool is wrapped: any exception becomes a readable `error:` string, never a traceback |
| **Bounded time** | regexes are written to avoid catastrophic backtracking; a 50,000-character input parses in under 0.1 s |

The last point is not theoretical. An early build had an unbounded month-name
run in the date parser that took **62 seconds** on a 50,000-character string —
O(n²) backtracking. It is now 0.077 s, and a regression test asserts the bound.

## Known limits

- `translate` and `transcreate` are only as good as a 1.7B model. Reliable for
  short UI labels, unreliable for long prose.
- `lint_i18n` is regex-based, not an AST. Tuned to avoid noise, so it will miss
  some cases rather than cry wolf.
- `length_overflow` compares character counts, not rendered width.
- `parse_address` covers the top metros and state capitals. It will not place a
  village.
- Aadhaar detection requires a valid Verhoeff checksum, so a mistyped number is
  not reported. That is deliberate: it removes almost all false positives.
- `parse_quantity` handles compound units like `mg/kg` for dimension reporting
  but does not convert them.

## Tests

```bash
pip install -e ".[dev]"
pytest -q            # 200 tests, no network
python tests/e2e.py  # drives the server through a real MCP client
```

## License

MIT.
