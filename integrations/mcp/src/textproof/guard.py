"""Input and path guards.

An MCP server runs with the user's permissions and is driven by a model. Two
things follow:

1. **Bound the work.** A model can pass a whole document to a tool that was
   designed for a UI label. Every entry point caps its input so a single call
   cannot stall the server.

2. **Bound the reach.** File-reading tools must not become a way to read
   `~/.ssh/id_rsa` because an agent was talked into it. Paths are confined to
   the working directory unless explicitly widened.
"""
from __future__ import annotations

import os
from pathlib import Path

# A UI string is short. A document is not. These caps are generous enough for
# real use and small enough that no single call can stall the server.
MAX_TEXT = 200_000          # characters
MAX_FILE_BYTES = 8_000_000  # 8 MB per locale file
MAX_FILES = 2_000           # files scanned per tree walk
MAX_CANDIDATES = 5_000      # lines in a find_similar pool

# Files that must never be read by a tool, whatever the path says.
SECRET_NAMES = {
    ".env", ".env.local", ".env.production", "id_rsa", "id_ed25519",
    "id_dsa", "id_ecdsa", ".netrc", ".pgpass", "credentials",
    "credentials.json", ".npmrc", ".pypirc", "secrets.yaml", "secrets.yml",
}
SECRET_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".keystore", ".jks"}
SECRET_DIRS = {".ssh", ".aws", ".gnupg", ".kube", ".docker"}


class GuardError(ValueError):
    """Raised when an input violates a guard. Message is safe to return."""


def check_text(text: str, field: str = "text") -> str:
    """Validate a text argument and return it unchanged."""
    if not isinstance(text, str):
        raise GuardError(f"{field} must be a string")
    if len(text) > MAX_TEXT:
        raise GuardError(
            f"{field} is {len(text):,} characters; the limit is {MAX_TEXT:,}. "
            "Split the input or raise TEXTPROOF_MAX_TEXT."
        )
    return text


def _limit(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def check_path(path: str, *, must_exist: bool = True) -> Path:
    """Resolve a path and confirm it is safe to read.

    Confined to the working directory unless TEXTPROOF_ALLOW_ANY_PATH=1.
    Secret files and directories are refused regardless.
    """
    if not isinstance(path, str) or not path.strip():
        raise GuardError("path must be a non-empty string")

    p = Path(path).expanduser()
    try:
        resolved = p.resolve(strict=must_exist)
    except (OSError, RuntimeError) as exc:
        raise GuardError(f"cannot resolve path: {exc}") from exc

    if must_exist and not resolved.exists():
        raise GuardError(f"path not found: {path}")

    parts = {part.lower() for part in resolved.parts}
    if parts & SECRET_DIRS:
        raise GuardError(f"refusing to read from a credential directory: {resolved.parent.name}")
    if resolved.name.lower() in SECRET_NAMES:
        raise GuardError(f"refusing to read a credential file: {resolved.name}")
    if resolved.suffix.lower() in SECRET_SUFFIXES:
        raise GuardError(f"refusing to read a key file: {resolved.name}")

    if os.environ.get("TEXTPROOF_ALLOW_ANY_PATH") != "1":
        root = Path.cwd().resolve()
        try:
            resolved.relative_to(root)
        except ValueError:
            raise GuardError(
                f"path is outside the working directory ({root}). "
                "Run the server from the project root, or set "
                "TEXTPROOF_ALLOW_ANY_PATH=1 to widen access."
            ) from None

    return resolved


def check_file_size(path: Path) -> None:
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise GuardError(f"cannot stat {path.name}: {exc}") from exc
    limit = _limit("TEXTPROOF_MAX_FILE_BYTES", MAX_FILE_BYTES)
    if size > limit:
        raise GuardError(
            f"{path.name} is {size:,} bytes; the limit is {limit:,}. "
            "Raise TEXTPROOF_MAX_FILE_BYTES to allow it."
        )


def check_candidates(lines: list[str]) -> list[str]:
    limit = _limit("TEXTPROOF_MAX_CANDIDATES", MAX_CANDIDATES)
    if len(lines) > limit:
        raise GuardError(f"{len(lines):,} candidates; the limit is {limit:,}")
    return lines
