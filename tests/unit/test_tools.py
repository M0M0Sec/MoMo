"""Tests for momo/tools/* helpers (roadmap task 3.7).

These modules (handshakes_dl, pcap_utils, iface_utils, upgrade_plugins) previously had
no direct coverage.
"""
from __future__ import annotations

import os
import time
from datetime import timedelta
from pathlib import Path

import pytest


# --------------------------------------------------------------------------- #
# handshakes_dl
# --------------------------------------------------------------------------- #
class TestHandshakesDl:
    def test_parse_since_units(self):
        from momo.tools.handshakes_dl import parse_since

        assert parse_since("7d") == timedelta(days=7)
        assert parse_since("24h") == timedelta(hours=24)
        assert parse_since("30m") == timedelta(minutes=30)
        assert parse_since(" 2D ") == timedelta(days=2)

    def test_parse_since_invalid(self):
        from momo.tools.handshakes_dl import parse_since

        with pytest.raises(ValueError):
            parse_since("nonsense")

    def test_collect_copies_recent_only(self, tmp_path):
        from momo.tools.handshakes_dl import collect

        src = tmp_path / "logs"
        day = src / "2026-01-01" / "handshakes"
        day.mkdir(parents=True)
        recent = day / "capture-00000.pcapng"
        recent.write_bytes(b"recent")
        old = day / "capture-00001.pcapng"
        old.write_bytes(b"old")
        # Make `old` older than the 1-hour window.
        old_ts = time.time() - 7200
        os.utime(old, (old_ts, old_ts))

        dest = tmp_path / "out"
        copied = collect(src, dest, timedelta(hours=1))
        assert copied == 1
        assert (dest / "capture-00000.pcapng").exists()
        assert not (dest / "capture-00001.pcapng").exists()


# --------------------------------------------------------------------------- #
# pcap_utils
# --------------------------------------------------------------------------- #
class TestPcapUtils:
    def test_next_capture_path_increments(self, tmp_path):
        from momo.tools.pcap_utils import next_capture_path

        p1 = next_capture_path(tmp_path)
        p1.write_bytes(b"x")
        p2 = next_capture_path(tmp_path)
        assert p1 != p2
        assert p1.name.endswith("-00000.pcapng")
        assert p2.name.endswith("-00001.pcapng")

    def test_rotate_files_keeps_max(self, tmp_path):
        from momo.tools.pcap_utils import rotate_files

        files = []
        for i in range(5):
            f = tmp_path / f"f{i}.pcapng"
            f.write_bytes(b"x")
            ts = time.time() - (5 - i) * 10  # f0 oldest, f4 newest
            os.utime(f, (ts, ts))
            files.append(f)
        rotate_files(files, max_archives=2)
        remaining = sorted(p.name for p in tmp_path.glob("*.pcapng"))
        assert remaining == ["f3.pcapng", "f4.pcapng"]  # 2 newest kept

    def test_make_safe_filename_latinize_and_illegal(self):
        from momo.tools.pcap_utils import make_safe_filename

        name = make_safe_filename(
            ssid="Café/Wörk:net", bssid="AA:BB:CC:DD:EE:FF", channel=6,
            template="{ssid}_{bssid}_{channel}", limit=32, unicode_ok=False, ws="-",
        )
        assert "/" not in name and ":" not in name
        assert "AA-BB-CC-DD-EE-FF" in name

    def test_make_safe_filename_hidden(self):
        from momo.tools.pcap_utils import make_safe_filename

        name = make_safe_filename("", "AA:BB:CC:DD:EE:FF", 1, "{ssid}", 32, True, "_")
        assert name == "hidden"

    def test_rename_with_collision_guard(self, tmp_path):
        from momo.tools.pcap_utils import rename_with_collision_guard

        (tmp_path / "a.pcapng").write_bytes(b"existing")
        src = tmp_path / "src.pcapng"
        src.write_bytes(b"new")
        out = rename_with_collision_guard(src, tmp_path / "a.pcapng")
        assert out.name == "a__2.pcapng"  # collision avoided
        assert out.read_bytes() == b"new"


# --------------------------------------------------------------------------- #
# iface_utils
# --------------------------------------------------------------------------- #
class TestIfaceUtils:
    def test_set_channel_builds_command(self, monkeypatch):
        from momo.tools import iface_utils

        calls = []
        monkeypatch.setattr(iface_utils, "_run", lambda cmd: calls.append(cmd))
        iface_utils.set_channel("wlan1", 11)
        assert ["iw", "wlan1", "set", "channel", "11"] in calls

    def test_set_monitor_mode_sequence(self, monkeypatch):
        from momo.tools import iface_utils

        calls = []
        monkeypatch.setattr(iface_utils, "_run", lambda cmd: calls.append(cmd))
        iface_utils.set_monitor_mode("wlan1")
        assert ["iw", "wlan1", "set", "type", "monitor"] in calls
        assert ["ip", "link", "set", "wlan1", "down"] in calls

    def test_randomize_mac_is_locally_administered(self, monkeypatch):
        from momo.tools import iface_utils

        monkeypatch.setattr(iface_utils, "_run", lambda cmd: None)
        mac = iface_utils.randomize_mac("wlan1")
        first_octet = int(mac.split(":")[0], 16)
        assert first_octet & 0x02  # local bit set
        assert not (first_octet & 0x01)  # unicast (multicast bit clear)
