"""Execution logging with secret redaction. Logs are appended as JSONL (reproducible, greppable)."""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parents[2] / "logs"
_SECRET_NAME = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL)", re.I)
_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),
    re.compile(r"AQ\.[0-9A-Za-z_\-]{20,}"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9._\-]{16,}"),
]


def redact(text: str) -> str:
    """Mask env-var secret values and common key shapes."""
    for name, val in os.environ.items():
        if val and len(val) >= 8 and _SECRET_NAME.search(name):
            text = text.replace(val, "[REDACTED]")
    for p in _PATTERNS:
        text = p.sub("[REDACTED]", text)
    return text


def log_event(event: str, log_dir: Path | None = None, **fields) -> Path:
    d = Path(log_dir) if log_dir else LOG_DIR
    d.mkdir(parents=True, exist_ok=True)
    rec = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "event": event, **fields}
    path = d / "execution.jsonl"
    with path.open("a", encoding="utf-8") as f:
        f.write(redact(json.dumps(rec, default=str)) + "\n")
    return path
