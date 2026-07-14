"""Credential Harvesting API endpoints (Flask blueprint).

Previously this module was written against FastAPI (APIRouter) and was never
registered with the Flask app, and its manager dependency returned None — so the
whole credential-harvesting surface was dead. It is now a Flask blueprint wired to
the real CredsManager, matching the other *_api blueprints.
"""
from __future__ import annotations

import asyncio
import logging

from flask import Blueprint, jsonify, request

logger = logging.getLogger(__name__)
creds_bp = Blueprint("creds", __name__, url_prefix="/api/creds")

# Global manager instance (set during app initialization)
_manager = None


def set_creds_manager(manager) -> None:
    """Inject the CredsManager instance. Call this at app startup."""
    global _manager
    _manager = manager


def _get_creds():
    """Return the CredsManager, creating an idle real one if none was injected.

    An un-started CredsManager reports running=False and empty collections — honest
    empty data rather than the old None placeholder that made every endpoint a no-op.
    """
    global _manager
    if _manager is None:
        from momo.infrastructure.creds import CredsManager
        _manager = CredsManager()
    return _manager


def _run(coro):
    """Run a coroutine to completion from a sync Flask view.

    asyncio.run creates, drives and CLOSES a fresh loop (even on exception), avoiding
    the per-request loop leak of new_event_loop()+run_until_complete without close.
    """
    return asyncio.run(coro)


@creds_bp.route("/status", methods=["GET"])
def get_status():
    """Get credential harvesting status/statistics."""
    return jsonify(_get_creds().stats)


@creds_bp.route("/start", methods=["POST"])
def start_harvesting():
    """Start credential harvesting."""
    manager = _get_creds()
    try:
        _run(manager.start())
        return jsonify({"status": "started"})
    except Exception as e:  # pragma: no cover - needs root/network
        logger.error("Failed to start creds: %s", e)
        return jsonify({"error": str(e)}), 500


@creds_bp.route("/stop", methods=["POST"])
def stop_harvesting():
    """Stop credential harvesting."""
    manager = _get_creds()
    try:
        _run(manager.stop())
        return jsonify({"status": "stopped"})
    except Exception as e:  # pragma: no cover - needs root/network
        logger.error("Failed to stop creds: %s", e)
        return jsonify({"error": str(e)}), 500


@creds_bp.route("/credentials", methods=["GET"])
def get_credentials():
    """Get captured credentials (optionally filtered by ?type=)."""
    manager = _get_creds()
    limit = request.args.get("limit", default=100, type=int)
    offset = request.args.get("offset", default=0, type=int)
    cred_type = request.args.get("type")

    creds = manager.all_credentials
    if cred_type:
        creds = [c for c in creds if c.get("type") == cred_type]
    total = len(creds)
    return jsonify({
        "credentials": creds[offset:offset + limit],
        "total": total,
        "offset": offset,
        "limit": limit,
    })


@creds_bp.route("/ntlm", methods=["GET"])
def get_ntlm_hashes():
    """Get captured NTLM hashes."""
    manager = _get_creds()
    if not manager._ntlm:
        return jsonify({"hashes": [], "total": 0})
    hashes = [
        {
            "timestamp": h.timestamp.isoformat(),
            "version": h.version.name,
            "username": h.username,
            "domain": h.domain,
            "source_ip": h.source_ip,
            "hashcat_format": h.hashcat_format,
        }
        for h in manager._ntlm.hashes
    ]
    return jsonify({"hashes": hashes, "total": len(hashes)})


@creds_bp.route("/http", methods=["GET"])
def get_http_credentials():
    """Get captured HTTP credentials."""
    manager = _get_creds()
    if not manager._http:
        return jsonify({"credentials": [], "total": 0})
    creds = [
        {
            "timestamp": c.timestamp.isoformat(),
            "type": c.auth_type.name,
            "host": c.host,
            "path": c.path,
            "username": c.username,
            "password": c.password if c.password else "[hidden]",
            "source_ip": c.source_ip,
        }
        for c in manager._http.credentials
    ]
    return jsonify({"credentials": creds, "total": len(creds)})


@creds_bp.route("/kerberos", methods=["GET"])
def get_kerberos_tickets():
    """Get captured Kerberos tickets."""
    manager = _get_creds()
    if not manager._kerberos:
        return jsonify({"tickets": [], "total": 0})
    tickets = [
        {
            "timestamp": t.timestamp.isoformat(),
            "username": t.username,
            "domain": t.domain,
            "spn": t.spn,
            "enc_type": t.enc_type.name,
            "hashcat_format": t.hashcat_format,
        }
        for t in manager._kerberos.tickets
    ]
    return jsonify({"tickets": tickets, "total": len(tickets)})


@creds_bp.route("/export", methods=["POST"])
def export_credentials():
    """Export captured credentials to files."""
    manager = _get_creds()
    body = request.get_json(silent=True) or {}
    directory = body.get("directory", "/tmp/creds")
    try:
        counts = manager.export_all(directory)
        return jsonify({
            "success": True,
            "files": counts,
            "total_exported": sum(counts.values()),
        })
    except Exception as e:
        logger.error("Export failed: %s", e)
        return jsonify({"error": str(e)}), 500


@creds_bp.route("/clear", methods=["POST", "DELETE"])
def clear_credentials():
    """Clear all captured credentials."""
    manager = _get_creds()
    if manager._ntlm:
        manager._ntlm._hashes.clear()
    if manager._http:
        manager._http.clear()
    if manager._responder:
        manager._responder.clear_queries()
    manager._all_creds.clear()
    return jsonify({"status": "cleared"})
