"""Tests for BLE fixes (roadmap tasks 5.1, 5.3)."""
from __future__ import annotations

import pytest

from momo.infrastructure.ble.beacon_spoofer import BeaconSpoofer


# --------------------------------------------------------------------------- #
# 5.1 — beacon packet correctness
# --------------------------------------------------------------------------- #
class TestBeaconPackets:
    def test_ibeacon_valid_length(self):
        spoofer = BeaconSpoofer()
        adv = spoofer._build_ibeacon("0" * 32, major=1, minor=2, tx_power=-59)
        # flags(3) + AD-len byte(1) + declared 0x1a(26) content = 30 bytes total.
        assert adv[3] == 0x1a
        assert len(adv) == 3 + 1 + 0x1a

    def test_ibeacon_rejects_bad_uuid_length(self):
        spoofer = BeaconSpoofer()
        with pytest.raises(ValueError):
            spoofer._build_ibeacon("abcd", 1, 1, -59)  # 2 bytes, not 16

    def test_ibeacon_rejects_non_hex_uuid(self):
        spoofer = BeaconSpoofer()
        with pytest.raises(ValueError):
            spoofer._build_ibeacon("zz" * 16, 1, 1, -59)

    def test_eddystone_length_byte_is_correct(self):
        spoofer = BeaconSpoofer()
        adv = spoofer._build_eddystone_url("https://momo.io")
        enc = spoofer._encode_url("https://momo.io")
        # The service-data length byte lives right after the 0x03 0x03 0xaa 0xfe UUID AD.
        sd_len = adv[7]
        assert sd_len == len(enc) + 5  # was the off-by-one bug (+6)
        # And the declared length must match the actual trailing bytes.
        assert sd_len == len(adv) - 8

    def test_eddystone_within_31_bytes(self):
        spoofer = BeaconSpoofer()
        adv = spoofer._build_eddystone_url("https://a.co")
        assert len(adv) <= 31


# --------------------------------------------------------------------------- #
# 5.3 — address normalization (no double counting, get_device finds it)
# --------------------------------------------------------------------------- #
@pytest.mark.asyncio
async def test_scanner_normalizes_stored_address():
    """A device stored from a lower-case address must be found via either case,
    and repeated scans must not double-count it."""
    from momo.infrastructure.ble.scanner import BLEDevice, MockBLEScanner

    s = MockBLEScanner()
    s.add_mock_device(BLEDevice(address="aa:bb:cc:dd:ee:ff", name="target"))
    await s.start()

    await s.scan()
    await s.scan()  # second sighting — must not create a second entry

    # Stored under a normalized (upper) key.
    assert "AA:BB:CC:DD:EE:FF" in s._devices
    assert len(s._devices) == 1

    # get_device finds it regardless of the case queried.
    assert s.get_device("aa:bb:cc:dd:ee:ff") is not None
    assert s.get_device("AA:BB:CC:DD:EE:FF") is not None
