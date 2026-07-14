"""Unit tests for momo.core.security.

Covers the roadmap gap (task 3.3): the core security helpers had zero direct
unit tests. Also locks in the path-traversal fix (task 0.6) and the
constant-time comparison fix (task 4.6).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from momo.core import security


class TestSanitizePath:
    """Task 0.6 — sanitize_path must reject traversal and sibling-prefix escapes."""

    def test_normal_path_allowed(self, tmp_path: Path):
        target = security.sanitize_path("sub/file.txt", tmp_path)
        assert target is not None
        assert target == (tmp_path / "sub/file.txt").resolve()

    def test_base_itself_allowed(self, tmp_path: Path):
        assert security.sanitize_path(".", tmp_path) == tmp_path.resolve()

    def test_dotdot_traversal_rejected(self, tmp_path: Path):
        assert security.sanitize_path("../etc/passwd", tmp_path) is None
        assert security.sanitize_path("../../root/secret", tmp_path) is None

    def test_absolute_path_escape_rejected(self, tmp_path: Path):
        assert security.sanitize_path("/etc/passwd", tmp_path) is None

    def test_sibling_prefix_escape_rejected(self, tmp_path: Path):
        """The exact bug the fix addresses: a sibling dir sharing a name prefix.

        base = <tmp>/logs ; a startswith() check would wrongly accept
        <tmp>/logs_evil because the string starts with "<tmp>/logs".
        """
        base = tmp_path / "logs"
        base.mkdir()
        (tmp_path / "logs_evil").mkdir()
        # Reach the sibling by climbing out and back into logs_evil.
        assert security.sanitize_path("../logs_evil/secret", base) is None


class TestSanitizeSsid:
    def test_none_and_empty(self):
        assert security.sanitize_ssid(None) == "<hidden>"
        assert security.sanitize_ssid("") == "<hidden>"

    def test_control_chars_stripped(self):
        assert security.sanitize_ssid("Home\x00\x1fNet") == "HomeNet"

    def test_length_capped(self):
        assert len(security.sanitize_ssid("A" * 200)) == 64


class TestSanitizeBssid:
    def test_valid_normalized_upper(self):
        assert security.sanitize_bssid("aa:bb:cc:dd:ee:ff") == "AA:BB:CC:DD:EE:FF"

    @pytest.mark.parametrize("bad", ["", "not-a-mac", "aa:bb:cc:dd:ee", "aabbccddeeff", None])
    def test_invalid_returns_none(self, bad):
        assert security.sanitize_bssid(bad) is None


class TestSanitizeInt:
    def test_bounds_and_fallback(self):
        assert security.sanitize_int("abc", default=7) == 7
        assert security.sanitize_int("5", min_val=10) == 10
        assert security.sanitize_int("100", max_val=50) == 50
        assert security.sanitize_int("25", min_val=0, max_val=50) == 25


class TestValidators:
    @pytest.mark.parametrize("iface,ok", [
        ("wlan0", True), ("wlxec750c53353a", True), ("mon0", True),
        ("", False), ("wlan0; rm -rf", False), ("a" * 33, False),
    ])
    def test_interface_name(self, iface, ok):
        assert security.validate_interface_name(iface) is ok

    def test_channel(self):
        assert security.validate_channel(6)
        assert security.validate_channel(165)
        assert not security.validate_channel(0)
        assert not security.validate_channel(200)


class TestIsLocalRequest:
    @pytest.mark.parametrize("addr", ["127.0.0.1", "192.168.1.5", "10.0.0.1", "172.16.0.1", "::1"])
    def test_local(self, addr):
        assert security.is_local_request(addr)

    @pytest.mark.parametrize("addr", ["8.8.8.8", "172.32.0.1", "203.0.113.1"])
    def test_remote(self, addr):
        assert not security.is_local_request(addr)


class TestConstantTimeCompare:
    """Task 4.6 — must be correct AND not crash on unequal lengths."""

    def test_equal(self):
        assert security.constant_time_compare("secret", "secret")

    def test_unequal_same_length(self):
        assert not security.constant_time_compare("secret", "sacret")

    def test_unequal_different_length(self):
        # Previously an early length-return; must simply be False, no exception.
        assert not security.constant_time_compare("short", "muchlongertoken")

    def test_empty(self):
        assert security.constant_time_compare("", "")


class TestIsSafeUpload:
    def test_allowed_extensions(self):
        assert security.is_safe_upload("capture.pcapng")
        assert security.is_safe_upload("hashes.22000")

    def test_dangerous_extensions_rejected(self):
        assert not security.is_safe_upload("payload.sh")
        assert not security.is_safe_upload("evil.py")

    def test_traversal_in_filename_rejected(self):
        assert not security.is_safe_upload("../../etc/passwd")
        assert not security.is_safe_upload("sub/dir/file.pcap")
