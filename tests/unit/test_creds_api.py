"""Tests for the credentials API (roadmap task 2.4).

The blueprint used to be FastAPI and was never registered; these tests prove it is
now wired into the Flask app and returns real (empty, honest) data.
"""
from __future__ import annotations

import os

import pytest


@pytest.fixture
def client():
    from momo.config import MomoConfig
    from momo.apps.momo_web import create_app
    from momo.apps.momo_web import creds_api

    creds_api.set_creds_manager(None)  # fresh idle manager
    os.environ["MOMO_UI_TOKEN"] = "c" * 16
    cfg = MomoConfig()
    cfg.web.require_token = False
    app = create_app(cfg)
    app.config["TESTING"] = True
    yield app.test_client()
    os.environ.pop("MOMO_UI_TOKEN", None)
    creds_api.set_creds_manager(None)


def test_blueprint_is_registered(client):
    """The route must exist (404 would mean it was never registered)."""
    resp = client.get("/api/creds/status")
    assert resp.status_code == 200


def test_status_reports_not_running(client):
    data = client.get("/api/creds/status").get_json()
    assert data["running"] is False
    assert data["total_credentials"] == 0


def test_credentials_empty_by_default(client):
    data = client.get("/api/creds/credentials").get_json()
    assert data == {"credentials": [], "total": 0, "offset": 0, "limit": 100}


def test_ntlm_http_kerberos_empty(client):
    assert client.get("/api/creds/ntlm").get_json() == {"hashes": [], "total": 0}
    assert client.get("/api/creds/http").get_json() == {"credentials": [], "total": 0}
    assert client.get("/api/creds/kerberos").get_json() == {"tickets": [], "total": 0}


def test_injected_manager_is_used(client):
    from momo.apps.momo_web import creds_api

    class FakeManager:
        _ntlm = _http = _kerberos = _responder = None

        @property
        def stats(self):
            return {"running": True, "total_credentials": 3}

        @property
        def all_credentials(self):
            return [{"type": "ntlm"}, {"type": "http"}, {"type": "ntlm"}]

    creds_api.set_creds_manager(FakeManager())
    assert client.get("/api/creds/status").get_json()["running"] is True
    filtered = client.get("/api/creds/credentials?type=ntlm").get_json()
    assert filtered["total"] == 2
