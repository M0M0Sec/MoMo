"""Tests for the cracking API real/mock backend split (roadmap task 2.5)."""
from __future__ import annotations

import pytest

from momo.apps.momo_web import cracking_api as ca


@pytest.fixture(autouse=True)
def _reset_manager():
    """Keep the module-global manager from leaking across tests."""
    ca.set_john_manager(None)
    yield
    ca.set_john_manager(None)


def test_defaults_to_mock_without_john(monkeypatch):
    # Force "john not installed".
    monkeypatch.setattr("shutil.which", lambda _name: None)
    assert ca._is_mock() is True


def test_injected_manager_wins():
    class Realish:
        _running = True

    ca.set_john_manager(Realish())
    assert isinstance(ca._get_john(), Realish)
    assert ca._is_mock() is False


def test_uses_real_manager_when_john_present(monkeypatch):
    monkeypatch.setattr("shutil.which", lambda _name: "/usr/bin/john")
    from momo.infrastructure.cracking import JohnManager

    assert isinstance(ca._get_john(), JohnManager)
    assert ca._is_mock() is False


def test_status_endpoint_reports_backend():
    import os

    os.environ["MOMO_UI_TOKEN"] = "k" * 16
    from momo.config import MomoConfig
    from momo.apps.momo_web import create_app

    cfg = MomoConfig()
    cfg.web.require_token = False
    client = create_app(cfg).test_client()
    resp = client.get("/api/cracking/status")
    assert resp.status_code == 200
    assert resp.get_json()["backend"] in ("john", "mock")
    os.environ.pop("MOMO_UI_TOKEN", None)
