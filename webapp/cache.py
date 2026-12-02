"""Bounded, private, credential-free cache for user-requested provider data."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import threading
import time


ROOT = Path(__file__).resolve().parents[1] / ".private-cache"
LOCK = threading.RLock()


def _path(kind: str, identity: str) -> Path:
    if kind not in {"market", "sec", "submissions", "filing", "overview", "quote", "research", "assumptions", "preliminary", "snapshot", "case", "assistant", "mandate", "failure"}:
        raise ValueError("Unsupported cache type.")
    digest = hashlib.sha256(identity.encode()).hexdigest()
    return ROOT / f"{kind}-{digest}.json"


def read(kind: str, identity: str, *, ttl_seconds: int) -> dict | None:
    path = _path(kind, identity)
    with LOCK:
        if not path.exists() or time.time() - path.stat().st_mtime > ttl_seconds:
            return None
        try:
            body = json.loads(path.read_text(encoding="utf-8"))
            return body if isinstance(body, dict) else None
        except (OSError, ValueError):
            return None


def write(kind: str, identity: str, body: dict, *, max_files: int = 40) -> None:
    path = _path(kind, identity)
    with LOCK:
        ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(body, default=str, separators=(",", ":")), encoding="utf-8")
        temporary.chmod(0o600)
        temporary.replace(path)
        # Limit each cache class independently; a market refresh must not evict
        # a still-valid mandate, valuation snapshot or reviewed AI record.
        files = sorted(ROOT.glob(f"{kind}-*.json"), key=lambda item: item.stat().st_mtime)
        for old in files[:-max_files]:
            old.unlink(missing_ok=True)


def stamp() -> str:
    return datetime.now(timezone.utc).isoformat()
