"""Locale file parsing and flattening.

Supports the formats that actually show up in Indic localisation work:
JSON (i18next, react-intl, vue-i18n), YAML, Java .properties, and gettext .po.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

SUPPORTED = {".json", ".yaml", ".yml", ".properties", ".po", ".strings", ".arb"}


def flatten(data: Any, prefix: str = "") -> dict[str, str]:
    """Flatten nested dicts into dotted keys. Lists become indexed keys."""
    out: dict[str, str] = {}
    if isinstance(data, dict):
        for k, v in data.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v, (dict, list)):
                out.update(flatten(v, key))
            else:
                out[key] = "" if v is None else str(v)
    elif isinstance(data, list):
        for i, v in enumerate(data):
            key = f"{prefix}.{i}" if prefix else str(i)
            if isinstance(v, (dict, list)):
                out.update(flatten(v, key))
            else:
                out[key] = "" if v is None else str(v)
    return out


def unflatten(data: dict[str, str]) -> dict[str, Any]:
    """Rebuild a nested dict from dotted keys."""
    root: dict[str, Any] = {}
    for key, value in data.items():
        parts = key.split(".")
        node = root
        for part in parts[:-1]:
            if part not in node or not isinstance(node[part], dict):
                node[part] = {}
            node = node[part]
        node[parts[-1]] = value
    return root


def _parse_properties(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", "!")):
            continue
        if "=" in line:
            k, v = line.split("=", 1)
        elif ":" in line:
            k, v = line.split(":", 1)
        else:
            continue
        out[k.strip()] = v.strip()
    return out


def _parse_po(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    msgid: str | None = None
    msgstr: str | None = None

    def flush() -> None:
        nonlocal msgid, msgstr
        if msgid is not None and msgstr is not None and msgid:
            out[msgid] = msgstr
        msgid, msgstr = None, None

    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("msgid "):
            flush()
            msgid = line[6:].strip().strip('"')
        elif line.startswith("msgstr "):
            msgstr = line[7:].strip().strip('"')
        elif line.startswith('"') and msgstr is not None:
            msgstr += line.strip('"')
        elif line.startswith('"') and msgid is not None:
            msgid += line.strip('"')
    flush()
    return out


def _parse_strings(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for m in re.finditer(r'"([^"]+)"\s*=\s*"((?:[^"\\]|\\.)*)"\s*;', text):
        out[m.group(1)] = m.group(2).replace('\\"', '"').replace("\\n", "\n")
    return out


def load_locale(path: str | Path) -> dict[str, str]:
    """Load a locale file into a flat key -> string mapping."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"locale file not found: {p}")
    suffix = p.suffix.lower()
    text = p.read_text(encoding="utf-8")

    if suffix in (".json", ".arb"):
        return flatten(json.loads(text))
    if suffix in (".yaml", ".yml"):
        try:
            import yaml
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("PyYAML is required for YAML locale files") from exc
        return flatten(yaml.safe_load(text) or {})
    if suffix == ".properties":
        return _parse_properties(text)
    if suffix == ".po":
        return _parse_po(text)
    if suffix == ".strings":
        return _parse_strings(text)
    raise ValueError(f"unsupported locale format: {suffix}")


def save_locale(path: str | Path, data: dict[str, str]) -> None:
    """Write a flat mapping back out, nesting dotted keys for JSON/YAML."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    suffix = p.suffix.lower()
    if suffix in (".json", ".arb"):
        p.write_text(json.dumps(unflatten(data), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    elif suffix in (".yaml", ".yml"):
        import yaml

        p.write_text(yaml.safe_dump(unflatten(data), allow_unicode=True, sort_keys=False), encoding="utf-8")
    elif suffix == ".properties":
        p.write_text("\n".join(f"{k}={v}" for k, v in data.items()) + "\n", encoding="utf-8")
    else:
        raise ValueError(f"cannot write locale format: {suffix}")


def find_locale_files(root: str | Path) -> list[Path]:
    """Find locale files under a directory, skipping build and vendor dirs."""
    skip = {"node_modules", ".git", "dist", "build", ".next", "vendor", "__pycache__", ".venv", "venv"}
    root = Path(root)
    found: list[Path] = []
    for p in root.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in SUPPORTED:
            continue
        if any(part in skip for part in p.parts):
            continue
        found.append(p)
    return sorted(found)


def guess_locale_code(path: str | Path) -> str:
    """Infer a locale code from a filename like hi.json, en-US.json, messages_hi.properties."""
    stem = Path(path).stem
    # The whole stem is the code: hi, en-US
    m = re.fullmatch(r"([A-Za-z]{2})(?:[-_][A-Za-z]{2,4})?", stem)
    if m:
        return m.group(1).lower()
    # Otherwise a separator-delimited code at the end: messages_ta, app.en-US
    m = re.search(r"[-_.]([A-Za-z]{2})(?:[-_][A-Za-z]{2,4})?$", stem)
    if m:
        return m.group(1).lower()
    return stem.lower()
