"""Unit tests for the aggressive-mode gate (roadmap task 1.1).

Locks in the safe default (aggressive off unless explicitly enabled) and the
newly-wired per-minute rate limiting.
"""
from __future__ import annotations

from momo.apps.momo_core.aggressive import (
    AggressiveState,
    TokenBucket,
    check_gate,
)
from momo.config import AggressiveConfig, ModeEnum


def _state(deauth_capacity: int = 0, assoc_capacity: int = 0) -> AggressiveState:
    return AggressiveState(
        assoc_bucket=TokenBucket(assoc_capacity, assoc_capacity, 0),
        deauth_bucket=TokenBucket(deauth_capacity, deauth_capacity, 0),
    )


def _gate(cfg, state, action="deauth", ssid=None, bssid=None, dry_run=False):
    return check_gate(ModeEnum.AGGRESSIVE, cfg, state, action, ssid, bssid, dry_run)


class TestDefaultSafety:
    def test_disabled_by_default_blocks(self):
        """Task 1.1 — a fresh config must NOT allow attacks."""
        cfg = AggressiveConfig()  # enabled defaults to False
        assert cfg.enabled is False
        res = _gate(cfg, _state())
        assert res.allowed is False
        assert res.reason == "disabled"

    def test_enabled_allows(self):
        cfg = AggressiveConfig(enabled=True, max_deauth_per_min=0)
        assert _gate(cfg, _state()).allowed is True

    def test_dry_run_blocks_even_when_enabled(self):
        cfg = AggressiveConfig(enabled=True)
        res = _gate(cfg, _state(), dry_run=True)
        assert res.allowed is False
        assert res.reason == "dry_run"


class TestRateLimiting:
    def test_rate_limit_exhausts(self):
        """Two deauths allowed, the third is blocked within the same minute."""
        cfg = AggressiveConfig(enabled=True, max_deauth_per_min=2)
        state = _state(deauth_capacity=2)
        assert _gate(cfg, state).allowed is True
        assert _gate(cfg, state).allowed is True
        res = _gate(cfg, state)
        assert res.allowed is False
        assert res.reason == "rate_limited"

    def test_zero_capacity_is_unlimited(self):
        cfg = AggressiveConfig(enabled=True, max_deauth_per_min=0)
        state = _state(deauth_capacity=0)
        for _ in range(50):
            assert _gate(cfg, state).allowed is True

    def test_assoc_and_deauth_buckets_are_independent(self):
        cfg = AggressiveConfig(enabled=True)
        state = _state(deauth_capacity=1, assoc_capacity=1)
        assert _gate(cfg, state, action="deauth").allowed is True
        assert _gate(cfg, state, action="deauth").allowed is False  # deauth exhausted
        assert _gate(cfg, state, action="assoc").allowed is True    # assoc still free


class TestTargetSelection:
    def test_blacklist_blocks(self):
        cfg = AggressiveConfig(enabled=True, ssid_blacklist=["HomeNet"])
        res = _gate(cfg, _state(), ssid="HomeNet")
        assert res.allowed is False
        assert res.reason == "blacklisted_ssid"

    def test_whitelist_blocks_others(self):
        cfg = AggressiveConfig(enabled=True, ssid_whitelist=["Target"])
        assert _gate(cfg, _state(), ssid="Other").allowed is False
        assert _gate(cfg, _state(), ssid="Target").allowed is True
