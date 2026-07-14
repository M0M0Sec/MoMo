"""Regression tests for admin-panel XSS hardening (roadmap task 1.3).

The web UI renders attacker-influenced data (SSIDs, BLE names, captured
credentials, cracked passwords) into innerHTML on the client. These tests assert
that every such page ships the escapeHtml helper and no longer interpolates the
sensitive fields raw. They can't run a JS engine, so they guard the source that
is served, catching regressions where someone re-adds an unescaped field.
"""
from __future__ import annotations

import os

import pytest


@pytest.fixture
def client():
    from momo.config import MomoConfig
    from momo.apps.momo_web import create_app

    os.environ["MOMO_UI_TOKEN"] = "x" * 16
    cfg = MomoConfig()
    cfg.web.require_token = False  # focus on markup, not auth
    app = create_app(cfg)
    app.config["TESTING"] = True
    yield app.test_client()
    os.environ.pop("MOMO_UI_TOKEN", None)


# (path, fields that must NOT appear raw in the served HTML)
PAGES = [
    ("/bluetooth", ["${d.address}", "${d.name || '<unknown>'}", "${b.uuid}"]),
    ("/eviltwin", ["${c.username}", "${c.password}", "${c.ssid}", "${c.mac_address}"]),
    ("/cracking", ["${c.password}", "${c.hash_file}", "${j.status}"]),
    ("/captures", ["${item.bssid}", "${item.ssid || '<hidden>'}"]),
    ("/map", ["${props.bssid}", "${props.encryption.toUpperCase()}"]),
]


@pytest.mark.parametrize("path,raw_fields", PAGES)
def test_page_has_escape_helper(client, path, raw_fields):
    resp = client.get(path)
    assert resp.status_code == 200
    assert b"escapeHtml" in resp.data, f"{path} is missing the escapeHtml helper"


@pytest.mark.parametrize("path,raw_fields", PAGES)
def test_page_has_no_raw_user_fields(client, path, raw_fields):
    html = client.get(path).data.decode()
    for raw in raw_fields:
        assert raw not in html, f"{path} still interpolates {raw!r} without escaping"
