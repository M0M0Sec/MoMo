"""Tests for the audit trail (roadmap task 7)."""
from __future__ import annotations

import json

from momo.core import audit as audit_mod


def test_audit_appends_records(tmp_path):
    audit_mod.set_audit_path(tmp_path / "audit.jsonl")
    audit_mod.audit("deauth.start", target_bssid="AA:BB:CC:DD:EE:FF", operator="alice")
    audit_mod.audit("deauth.stop", target_bssid="AA:BB:CC:DD:EE:FF")

    records = audit_mod.read_audit()
    assert len(records) == 2
    assert records[0]["action"] == "deauth.start"
    assert records[0]["target_bssid"] == "AA:BB:CC:DD:EE:FF"
    assert records[0]["operator"] == "alice"
    assert "ts" in records[0]  # timestamped


def test_audit_file_is_owner_only(tmp_path):
    path = tmp_path / "audit.jsonl"
    audit_mod.set_audit_path(path)
    audit_mod.audit("test.action")
    assert (path.stat().st_mode & 0o777) == 0o600


def test_audit_never_raises_on_bad_path(tmp_path):
    # A directory that cannot be created (path under a file) must not raise.
    blocker = tmp_path / "blocker"
    blocker.write_text("x")
    audit_mod.set_audit_path(blocker / "sub" / "audit.jsonl")
    audit_mod.audit("test.action")  # must not raise


def test_read_audit_limit(tmp_path):
    audit_mod.set_audit_path(tmp_path / "audit.jsonl")
    for i in range(10):
        audit_mod.audit("tick", n=i)
    recent = audit_mod.read_audit(limit=3)
    assert [r["n"] for r in recent] == [7, 8, 9]  # newest last


def test_records_are_valid_json(tmp_path):
    path = tmp_path / "audit.jsonl"
    audit_mod.set_audit_path(path)
    audit_mod.audit("x", value=1)
    for line in path.read_text().splitlines():
        json.loads(line)  # must not raise
