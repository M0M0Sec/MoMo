"""Smoke coverage for the *_api Flask blueprints (roadmap task 3.4).

Most API blueprints (ble/hardware/sdr/wpa3/karma/management/capability) had no direct
tests. This drives their no-argument GET endpoints against the app with mock managers,
verifying each blueprint is registered and its read endpoints respond 200.
"""
from __future__ import annotations

import os

import pytest


@pytest.fixture(scope="module")
def client():
    from momo.config import MomoConfig
    from momo.apps.momo_web import create_app

    os.environ["MOMO_UI_TOKEN"] = "s" * 16
    cfg = MomoConfig()
    cfg.web.require_token = False
    app = create_app(cfg)
    app.config["TESTING"] = True
    yield app.test_client()
    os.environ.pop("MOMO_UI_TOKEN", None)


# GET endpoints that should respond 200 with the default mock managers.
OK_ENDPOINTS = [
    "/api/ble/devices",
    "/api/ble/beacons",
    "/api/ble/stats",
    "/api/hardware/status",
    "/api/hardware/wifi",
    "/api/hardware/bluetooth",
    "/api/sdr/status",
    "/api/sdr/devices",
    "/api/wpa3/downgradable",
    "/api/wpa3/deauth-vulnerable",
    "/api/wpa3/history",
    "/api/wpa3/stats",
    "/api/karma/karma/status",
    "/api/karma/mana/status",
    "/api/management/status",
    "/api/management/clients",
    "/api/management/whitelist",
    "/api/management/interfaces",
    "/api/capability/status",
    "/api/capability/features",
]


@pytest.mark.parametrize("path", OK_ENDPOINTS)
def test_get_endpoint_ok(client, path):
    resp = client.get(path)
    assert resp.status_code == 200, f"{path} -> {resp.status_code}: {resp.data[:200]!r}"


def test_unknown_api_route_404(client):
    assert client.get("/api/does-not-exist").status_code == 404


def test_all_expected_blueprints_registered(client):
    app = client.application
    prefixes = {r.rule.split("/")[1:3] and "/".join(r.rule.split("/")[:3]) for r in app.url_map.iter_rules()}
    for expected in ("/api/ble", "/api/hardware", "/api/sdr", "/api/wpa3",
                     "/api/karma", "/api/management", "/api/capability",
                     "/api/creds", "/api/cracking", "/api/eviltwin"):
        assert expected in prefixes, f"blueprint {expected} not registered"
