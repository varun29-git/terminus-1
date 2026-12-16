# indic-mcp

<!-- mcp-name: io.github.varun29-git/indic-mcp -->

**The Indic language layer for AI agents.**

Your coding agent writes your React app. It cannot tell you that your Hindi
translation dropped a `{name}` placeholder, that your Tamil button label is
2.8× too long, or that your Marathi plural is missing its `other` branch.

`indic-mcp` gives it that sense. Twelve tools across eight Indian languages,
in the shape developers already understand: **LSP, but for human languages.**

```
$ validate_locale en.json hi.json

error    placeholder_missing    checkout.greeting   {name} dropped
error    html_tag_mismatch      checkout.terms      <b> lost in translation
error    script_mismatch        checkout.support    English text in a Hindi file
error    missing_key            checkout.cancel     key absent
warning  length_overflow        checkout.pay        2.4x base length
warning  untranslated           checkout.support    identical to English
```

Six real defects, found in under a second, with no model and no network.

---

## Why this exists

Every MCP server today wraps an external API — GitHub, Slack, Postgres. None of
them give an agent a sense of **language correctness**. That gap is invisible
until you ship to India, and then it is everywhere: dropped placeholders,
broken plurals, text that overflows the button, English left in the Hindi file.

India has 22 scheduled languages and roughly 600 million people who use a
non-English language daily. Almost none of the software they use is tested in
their language. The tooling gap is the reason.

## The design principle

**A validator that hallucinates is worse than no validator.**

So the split is strict:

| Layer | Does | Runs |
|---|---|---|
| **Deterministic** | detection, transliteration, validation, linting, test data | offline, instant, reproducible |
| **Model** | translation, transcreation, explanation | needs an endpoint |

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

The deterministic tools work immediately. For `translate`, `transcreate`,
`explain` and `roundtrip_check`, point it at any OpenAI-compatible server:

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
{
  "mcpServers": {
    "indic": { "command": "uvx", "args": ["indic-mcp"] }
  }
}
```

**VS Code** — `.vscode/mcp.json`

```json
{
  "servers": {
    "indic": { "type": "stdio", "command": "uvx", "args": ["indic-mcp"] }
  }
}
```

**Cline / Roo Code** — MCP Servers → Add → command `uvx`, args `indic-mcp`.

## The 30-second demo

Point your agent at a repo with a half-finished translation and ask:

> *"Localise this app to Hindi and Tamil, then check it."*

The agent will:

1. `audit_locales` — find every locale file, report coverage per language
2. `translate` — fill the gaps
3. `validate_locale` — return the diagnostics above
4. `lint_i18n` — find `"Hello " + name`, `toLocaleDateString()`, hardcoded `₹`
5. Fix what it found, then re-run until clean

That loop is the product. It is the difference between "the agent wrote some
Hindi" and "the agent shipped a correct Hindi build."

## Tools

### see — understand the text

| Tool | What it does |
|---|---|
| `detect_language` | script, candidate languages, code-mixing ratio |
| `transliterate` | Devanagari ↔ Latin, ISO 15919 (`नमस्ते` ↔ `namaste`) |
| `slugify` | ASCII slug from Indic text (`भारत` → `bharata`) |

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
| `lint_i18n` | source-code anti-patterns: concatenation, locale-less formatting, hardcoded dates and currency |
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
- **Not a replacement for a translator.** It is the thing that stops a
  translator's work from being silently broken by a code change.

## Two tools were removed, on purpose

An earlier build shipped `explain` (describe a string's register and nuance)
and `roundtrip_check` (translate to English and back, score the drift). Both
were cut after testing against the real model:

| Tool | What happened | Why it is gone |
|---|---|---|
| `explain` | asked to analyse `आप कैसे हैं?`, the model **answered** it ("मैं ठीक हूँ, धन्यवाद") | a 1.7B model cannot reliably do meta-linguistic analysis |
| `roundtrip_check` | asked to back-translate `सहेजें`, the model hallucinated ("मैं एक AI सहायक हूँ…") | Indic→English is this model's weakest direction |

A tool that returns confident nonsense is worse than no tool. `check_consistency`
replaced `roundtrip_check`: it is deterministic, needs no model, and catches a
defect that actually ships — the same English string rendered two different
ways in one locale file.

## Known limits

- `translate` and `transcreate` are only as good as a 1.7B model. They are
  reliable for short UI labels and unreliable for long prose. The placeholder
  guard retries when a `{name}` is lost, but it cannot judge fluency.
- `lint_i18n` is regex-based, not an AST. It is tuned to avoid noise, so it
  will miss some cases rather than cry wolf.
- `length_overflow` compares character counts, not rendered width. It is a
  proxy for UI overflow, not a measurement.

## Tests

```bash
pip install -e ".[dev]"
pytest -q          # 60 tests, no network
python tests/e2e.py  # drives the server through a real MCP client
```

## License

MIT.
