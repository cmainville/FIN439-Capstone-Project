"""Load optional local credentials without printing or persisting their values."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]


def load_local_env() -> None:
    load_dotenv(ROOT / ".env", override=False)


def connection_flags() -> dict[str, bool]:
    load_local_env()
    return {name: bool(os.environ.get(name)) for name in
            ("ALPHA_VANTAGE_API_KEY", "GENAI_API_KEY", "SEC_USER_AGENT")}
