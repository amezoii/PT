"""Configuration loaded from the environment (or a local .env file)."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv() -> None:
    """Minimal .env loader so we don't need an extra dependency."""
    env_file = ROOT / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip("'\""))


_load_dotenv()

REBRICKABLE_API_KEY = os.environ.get("REBRICKABLE_API_KEY", "").strip()
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "").strip()
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "claude-opus-5").strip()
DB_PATH = Path(os.environ.get("BODHIS_BRICKS_DB", ROOT / "bodhis_bricks.db"))
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8000"))

# Offline mode serves a small bundled catalog instead of calling Rebrickable.
# Turned on automatically when no API key is present.
OFFLINE = os.environ.get("BODHIS_BRICKS_OFFLINE", "").lower() in {"1", "true", "yes"}


def rebrickable_enabled() -> bool:
    return bool(REBRICKABLE_API_KEY) and not OFFLINE


def claude_enabled() -> bool:
    return bool(ANTHROPIC_API_KEY)
