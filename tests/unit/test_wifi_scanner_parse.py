"""Tests for iw-scan security classification (roadmap task 2.9).

The old parser labelled anything with WPA/RSN as "wpa2", so WPA3, OWE, WPA1 and
Enterprise were all reported as WPA2. These tests pin the corrected classification.
"""
from __future__ import annotations

from momo.infrastructure.wifi.scanner import ScanConfig, WiFiScanner


def _parse(block: str):
    scanner = WiFiScanner(ScanConfig(interface="wlan0"))
    return scanner._parse_iw_output(block)


def _bss(bssid: str, ssid: str, security_lines: str) -> str:
    return (
        f"BSS {bssid}(on wlan0)\n"
        f"\tfreq: 2412\n"
        f"\tsignal: -45.00 dBm\n"
        f"\tSSID: {ssid}\n"
        f"{security_lines}"
    )


RSN_PSK = "\tRSN:\t * Version: 1\n\t\t * Authentication suites: PSK\n"
RSN_SAE = "\tRSN:\t * Version: 1\n\t\t * Authentication suites: SAE\n"
RSN_PSK_SAE = "\tRSN:\t * Version: 1\n\t\t * Authentication suites: PSK SAE\n"
RSN_OWE = "\tRSN:\t * Version: 1\n\t\t * Authentication suites: OWE\n"
RSN_ENT = "\tRSN:\t * Version: 1\n\t\t * Authentication suites: IEEE 802.1X\n"
WPA1 = "\tWPA:\t * Version: 1\n\t\t * Authentication suites: PSK\n"


def test_wpa2_psk():
    r = _parse(_bss("aa:bb:cc:dd:ee:01", "Net2", RSN_PSK))[0]
    assert r.encryption == "wpa2"


def test_wpa3_sae():
    r = _parse(_bss("aa:bb:cc:dd:ee:02", "Net3", RSN_SAE))[0]
    assert r.encryption == "wpa3"


def test_wpa3_transition_psk_sae_is_wpa3():
    r = _parse(_bss("aa:bb:cc:dd:ee:03", "NetT", RSN_PSK_SAE))[0]
    assert r.encryption == "wpa3"


def test_owe_enhanced_open():
    r = _parse(_bss("aa:bb:cc:dd:ee:04", "NetO", RSN_OWE))[0]
    assert r.encryption == "owe"


def test_wpa2_enterprise():
    r = _parse(_bss("aa:bb:cc:dd:ee:05", "NetE", RSN_ENT))[0]
    assert r.encryption == "wpa2-enterprise"


def test_wpa1_only():
    r = _parse(_bss("aa:bb:cc:dd:ee:06", "NetOld", WPA1))[0]
    assert r.encryption == "wpa"


def test_open_network():
    r = _parse(_bss("aa:bb:cc:dd:ee:07", "OpenNet", ""))[0]
    assert r.encryption == "open"


def test_mixed_wpa1_wpa2_prefers_wpa2():
    r = _parse(_bss("aa:bb:cc:dd:ee:08", "Mixed", WPA1 + RSN_PSK))[0]
    assert r.encryption == "wpa2"


def test_multiple_bss_classified_independently():
    block = (
        _bss("aa:bb:cc:dd:ee:10", "A", RSN_SAE)
        + _bss("aa:bb:cc:dd:ee:11", "B", RSN_PSK)
        + _bss("aa:bb:cc:dd:ee:12", "C", "")
    )
    results = _parse(block)
    enc = {r.ssid: r.encryption for r in results}
    assert enc == {"A": "wpa3", "B": "wpa2", "C": "open"}
