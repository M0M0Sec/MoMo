"""CSRF protection tests (roadmap task 1.4)."""
from __future__ import annotations

import os

import pytest


@pytest.fixture
def client():
    from momo.config import MomoConfig
    from momo.apps.momo_web import create_app

    os.environ["MOMO_UI_TOKEN"] = "z" * 16
    cfg = MomoConfig()
    cfg.web.require_token = False  # isolate CSRF behaviour from auth
    app = create_app(cfg)
    app.config["TESTING"] = True
    yield app.test_client()
    os.environ.pop("MOMO_UI_TOKEN", None)


class TestCsrfGuard:
    def test_cross_origin_post_rejected(self, client):
        """A POST carrying a foreign Origin is blocked with 403."""
        resp = client.post(
            "/api/captures/start",
            headers={"Origin": "http://evil.example.com"},
            json={},
        )
        assert resp.status_code == 403
        assert b"csrf_origin_mismatch" in resp.data

    def test_same_origin_post_not_csrf_blocked(self, client):
        """A same-origin POST is not blocked by the CSRF guard (may still 4xx for other reasons)."""
        resp = client.post(
            "/api/captures/start",
            headers={"Origin": "http://localhost"},
            environ_base={"HTTP_HOST": "localhost"},
            json={},
        )
        assert resp.status_code != 403

    def test_no_origin_post_passes_csrf(self, client):
        """Non-browser clients (no Origin/Referer) have no CSRF surface and pass the guard."""
        resp = client.post("/api/captures/start", json={})
        assert resp.status_code != 403

    def test_cross_origin_get_allowed(self, client):
        """CSRF guard only applies to state-changing methods; GET is unaffected."""
        resp = client.get(
            "/api/status", headers={"Origin": "http://evil.example.com"}
        )
        assert resp.status_code != 403

    def test_session_cookie_is_samesite_strict(self, client):
        """The session cookie must be SameSite=Strict + HttpOnly."""
        app = client.application
        assert app.config["SESSION_COOKIE_SAMESITE"] == "Strict"
        assert app.config["SESSION_COOKIE_HTTPONLY"] is True
