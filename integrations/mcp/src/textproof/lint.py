"""Source-code i18n anti-pattern detection.

These are heuristics, not a compiler. Each finding names the pattern it
matched so a developer can judge it in one glance. The goal is to catch the
locale bugs that ship silently: string concatenation, locale-less formatting,
and hardcoded date shapes.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from pathlib import Path

SOURCE_SUFFIXES = {".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".py", ".html"}
SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", "vendor", "__pycache__", ".venv", "venv", "coverage"}


@dataclass
class Finding:
    severity: str
    code: str
    file: str
    line: int
    snippet: str
    message: str

    def to_dict(self) -> dict:
        return asdict(self)


# (regex, code, severity, message)
RULES: list[tuple[str, str, str, str]] = [
    (
        r"""["'`][^"'`]{3,}["'`]\s*\+\s*[A-Za-z_$][\w$.]*""",
        "string_concat",
        "warning",
        "translatable text concatenated with a variable; word order differs across languages — use a placeholder",
    ),
    (
        r"\.toLocaleDateString\(\s*\)",
        "locale_less_date",
        "warning",
        "toLocaleDateString() with no locale uses the host locale; pass an explicit locale",
    ),
    (
        r"\.toLocaleString\(\s*\)",
        "locale_less_number",
        "warning",
        "toLocaleString() with no locale uses the host locale; pass an explicit locale",
    ),
    (
        r"new Intl\.(?:NumberFormat|DateTimeFormat)\(\s*\)",
        "intl_no_locale",
        "warning",
        "Intl formatter constructed with no locale; pass the active locale",
    ),
    (
        r"""["'](?:0?[1-9]|1[0-2])[/-](?:0?[1-9]|[12]\d|3[01])[/-](?:19|20)\d{2}["']""",
        "hardcoded_date_format",
        "warning",
        "hardcoded date pattern; day/month order is ambiguous across locales — use a formatter",
    ),
    (
        r"\.toUpperCase\(\s*\)|\.toLowerCase\(\s*\)",
        "locale_less_case",
        "info",
        "case conversion without a locale; Turkish dotted-i and similar rules differ by locale",
    ),
    (
        r"""["'](?:₹|\$|€|£|¥)\s*["']\s*\+""",
        "hardcoded_currency",
        "warning",
        "hardcoded currency symbol; use Intl.NumberFormat with style: 'currency'",
    ),
    (
        r"""\b(?:alert|confirm|prompt)\(\s*["'][^"']{3,}["']""",
        "hardcoded_dialog",
        "info",
        "hardcoded dialog text; route it through the translation layer",
    ),
]

# JSX / HTML text nodes that look like user-facing English.
JSX_TEXT = re.compile(r">\s*([A-Z][A-Za-z][^<>{}\n]{4,60})\s*<")


def _iter_source(root: Path):
    for p in root.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in SOURCE_SUFFIXES:
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        yield p


def lint_file(path: Path, root: Path | None = None) -> list[Finding]:
    findings: list[Finding] = []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return findings

    rel = str(path.relative_to(root)) if root and path.is_relative_to(root) else str(path)

    for i, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("//", "#", "*", "/*")):
            continue
        for pattern, code, severity, message in RULES:
            if re.search(pattern, line):
                findings.append(Finding(severity, code, rel, i, stripped[:120], message))
        m = JSX_TEXT.search(line)
        if m and not re.search(r"\{t\(|i18n|\$t\(", line):
            findings.append(Finding(
                "info", "unlocalized_jsx_text", rel, i, stripped[:120],
                f"literal UI text {m.group(1)[:40]!r} is not routed through the translation layer",
            ))
    return findings


def lint_tree(root: str | Path) -> list[Finding]:
    root = Path(root)
    if not root.exists():
        raise FileNotFoundError(f"path not found: {root}")
    if root.is_file():
        return lint_file(root)
    out: list[Finding] = []
    for p in _iter_source(root):
        out.extend(lint_file(p, root))
    out.sort(key=lambda f: (f.file, f.line))
    return out


def summarize(findings: list[Finding]) -> dict:
    counts = {"error": 0, "warning": 0, "info": 0}
    by_code: dict[str, int] = {}
    files: set[str] = set()
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1
        by_code[f.code] = by_code.get(f.code, 0) + 1
        files.add(f.file)
    return {"counts": counts, "by_code": by_code, "files": len(files), "total": len(findings)}
