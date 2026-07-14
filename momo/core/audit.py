"""Append-only audit trail for offensive actions (roadmap task 7 — accountability).

An authorized-testing tool should record what it did, when, and against which target, so
operators can prove scope compliance. This writes structured JSON lines to an
owner-only file. It is best-effort: a logging failure never blocks an operation.

Usage:
    from momo.core.audit import audit
    audit("deauth.start", target_bssid="AA:BB:...", ssid="Corp", operator="alice")
"""
from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_DEFAULT_PATH = Path("/opt/momo/logs/audit.jsonl")
_audit_path: Path = _DEFAULT_PATH


def set_audit_path(path: Path | str) -> None:
    """Point the audit trail at a specific file (call once at startup)."""
    global _audit_path  # noqa: PLW0603 — module-level configuration
    _audit_path = Path(path)


def audit(action: str, **fields: Any) -> None:
    """Append a timestamped audit record. Never raises."""
    record = {
        "ts": datetime.now(UTC).isoformat(),
        "action": action,
        **fields,
    }
    line = json.dumps(record, default=str, ensure_ascii=False)
    try:
        _audit_path.parent.mkdir(parents=True, exist_ok=True)
        # Create owner-only, then append.
        if not _audit_path.exists():
            _audit_path.touch(mode=0o600)
        with _audit_path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError as exc:  # pragma: no cover - depends on fs permissions
        logger.warning("audit write failed (%s): %s", exc, line)


def read_audit(limit: int = 100) -> list[dict[str, Any]]:
    """Return the most recent audit records (newest last)."""
    try:
        lines = _audit_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    records = []
    for line in lines[-limit:]:
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return records
