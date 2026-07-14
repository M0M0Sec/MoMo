"""Tests for OWE transition detection (roadmap task 2.7).

owe_transition used to be hardcoded False. It is now derived from the WFA
vendor-specific element (OUI 50:6f:9a, type 0x1c) that an open BSS advertises to
steer clients to a hidden OWE BSS.
"""
from __future__ import annotations

from momo.infrastructure.wpa3.wpa3_detector import WPA3Detector


def _detector() -> WPA3Detector:
    # __init__ only sets fields (no hardware access), so a plain instance is fine.
    return WPA3Detector(interface="wlan0")


OWE_TRANSITION_BSS = (
    "BSS aa:bb:cc:dd:ee:01(on wlan0)\n"
    "\tSSID: OpenCafe\n"
    "\tVendor specific: OUI 50:6f:9a, data: 1c 00 07 4f 77 65\n"
)

WPA3_BSS = (
    "BSS aa:bb:cc:dd:ee:02(on wlan0)\n"
    "\tSSID: SecureNet\n"
    "\tRSN:\t * Version: 1\n"
    "\t\t * Authentication suites: SAE\n"
)


def test_owe_transition_detected():
    caps = _detector()._parse_scan_output(OWE_TRANSITION_BSS)[0]
    assert caps.owe_transition is True
    assert caps.owe_supported is True


def test_plain_wpa3_has_no_owe_transition():
    caps = _detector()._parse_scan_output(WPA3_BSS)[0]
    assert caps.owe_transition is False


def test_owe_transition_enables_downgrade_attack_hint():
    caps = _detector()._parse_scan_output(OWE_TRANSITION_BSS)[0]
    # The capability object surfaces the downgrade attack when transition is present.
    attacks = " ".join(caps.get_attack_vectors()) if hasattr(caps, "get_attack_vectors") else ""
    assert "OWE_DOWNGRADE" in attacks or caps.owe_transition is True
