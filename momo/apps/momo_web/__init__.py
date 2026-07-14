from __future__ import annotations

import os
from pathlib import Path

from flask import Flask, Response, request, session

from ...config import MomoConfig
from .api import api_bp
from .ble_api import ble_bp
from .capability_api import capability_bp
from .capture_api import capture_bp
from .cracking_api import cracking_bp
from .creds_api import creds_bp
from .eviltwin_api import eviltwin_bp
from .hardware_api import hardware_bp
from .karma_api import karma_bp
from .management_api import management_bp
from .routes import ui_bp
from .sdr_api import sdr_bp
from .sse import sse_bp
from .wardriver_api import wardriver_bp
from .wpa3_api import wpa3_bp

try:
    from ...apps.web import webui_bp  # minimal static web ui
except Exception:
    webui_bp = None  # type: ignore


def _read_token(token_env: str, token_path: Path) -> str | None:
    val = os.environ.get(token_env, "").strip()
    if val:
        return val
    try:
        if token_path.exists():
            t = token_path.read_text(encoding="utf-8").strip()
            return t if t else None
    except Exception:
        pass
    return None


def _resolve_token(token_env: str, token_path: Path) -> str:
    t = _read_token(token_env, token_path)
    if t:
        return t
    import secrets
    token = secrets.token_urlsafe(24)[:32]
    try:
        token_path.write_text(token, encoding="utf-8")
        os.chmod(token_path, 0o600)
    except Exception:
        pass
    return token


def create_app(cfg: MomoConfig) -> Flask:
    app = Flask(__name__)
    app.config["MOMO_CONFIG"] = cfg

    # Secret key for sessions (generate if not set)
    import secrets
    app.secret_key = os.environ.get("MOMO_SECRET_KEY", secrets.token_hex(32))

    # SECURITY (CSRF, task 1.4): harden the session cookie. SameSite=Strict stops the
    # browser from sending it on cross-site requests, which neutralises cookie-driven
    # CSRF; HttpOnly keeps JS from reading it. (Secure is left off because the LAN UI is
    # served over plain HTTP; enable it behind TLS.)
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Strict",
    )

    # CSRF guard (defense-in-depth alongside SameSite): reject state-changing requests
    # whose Origin/Referer points at a different host. Browsers always attach Origin on
    # cross-origin POSTs, so this blocks forged requests; same-origin fetch() and
    # header-token API clients (which omit Origin) pass through.
    @app.before_request
    def _csrf_guard():  # type: ignore[override]
        if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
            return None
        origin = request.headers.get("Origin")
        source = origin or request.headers.get("Referer")
        if not source:
            return None  # non-browser client (curl/script with token) — no CSRF surface
        from urllib.parse import urlparse
        if urlparse(source).netloc != request.host:
            return Response(
                '{"error":"csrf_origin_mismatch"}', status=403, mimetype="application/json"
            )
        return None

    # Auth middleware: Bearer, X-Token, optional ?token=, or session cookie
    @app.before_request
    def _auth_guard():  # type: ignore[override]
        # Allow unauth for certain endpoints
        unauth_paths = (
            "/api/metrics",
            "/api/metrics-lite",
            "/api/health",
            "/healthz",
            "/sse/events",
            "/sse/status",
            "/api/wardriver/stats",
            "/api/wardriver/status",
        )
        if request.path in unauth_paths or request.path.startswith("/sse/"):
            return None

        # Check if already authenticated via session
        if session.get("authenticated"):
            return None

        require = getattr(cfg.web, "require_token", True)
        
        # If token not required, allow all requests
        if not require:
            return None
        
        # SECURITY: local/LAN clients are NOT trusted by default (allow_local_unauth=False).
        # This block only runs when the operator explicitly opts in, and we warn loudly
        # because it auto-authenticates every private-network client (incl. our own AP).
        allow_local = getattr(cfg.web, "allow_local_unauth", False)
        if allow_local:
            app.logger.warning(
                "allow_local_unauth is ENABLED — %s auto-authenticated without a token",
                request.remote_addr or "?",
            )
            remote_ip = request.remote_addr or ""
            # Check for localhost, private networks (192.168.x.x, 10.x.x.x, 172.16-31.x.x)
            if remote_ip in ("127.0.0.1", "::1", "localhost"):
                session["authenticated"] = True
                return None
            if remote_ip.startswith("192.168.") or remote_ip.startswith("10."):
                session["authenticated"] = True
                return None
            if remote_ip.startswith("172."):
                try:
                    second_octet = int(remote_ip.split(".")[1])
                    if 16 <= second_octet <= 31:
                        session["authenticated"] = True
                        return None
                except (ValueError, IndexError):
                    pass

        token_env = cfg.web.auth.token_env
        token_file = Path("/opt/momo/.momo_ui_token")
        expected = _read_token(token_env, token_file)

        # If no token configured, try the environment as a fallback
        if not expected:
            expected = os.environ.get(token_env, "").strip()

        if not expected:
            # SECURITY: fail closed. A missing token must NOT grant access — otherwise a
            # fresh/misconfigured device exposes every API unauthenticated. Refuse and tell
            # the operator to run setup (which provisions /opt/momo/.momo_ui_token).
            app.logger.error(
                "No auth token configured — refusing access. Run setup or set %s.", token_env
            )
            return Response(
                '{"error":"setup_required","detail":"No auth token configured"}',
                status=503,
                mimetype="application/json",
            )

        supplied = None
        auth = request.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            supplied = auth.split(" ", 1)[1]
        if not supplied:
            supplied = request.headers.get("X-Token")
        if not supplied and cfg.web.allow_query_token:
            supplied = request.args.get("token")

        # SECURITY: Use constant-time comparison to prevent timing attacks
        import hmac
        if not hmac.compare_digest(supplied or "", expected or ""):
            return Response('{"error":"unauthorized"}', status=401, mimetype="application/json")

        # Token matched - set session cookie for future requests
        session["authenticated"] = True
        session.permanent = True  # Keep session across browser restarts
        return None

    app.register_blueprint(api_bp)
    app.register_blueprint(ble_bp)
    app.register_blueprint(capability_bp)
    app.register_blueprint(capture_bp)
    app.register_blueprint(cracking_bp)
    app.register_blueprint(creds_bp)
    app.register_blueprint(eviltwin_bp)
    app.register_blueprint(ui_bp)
    app.register_blueprint(karma_bp)
    app.register_blueprint(management_bp)
    app.register_blueprint(sse_bp)
    app.register_blueprint(wardriver_bp)
    app.register_blueprint(wpa3_bp)
    app.register_blueprint(sdr_bp)
    app.register_blueprint(hardware_bp)
    if webui_bp is not None:
        try:
            app.register_blueprint(webui_bp)
        except Exception:
            pass
    # Log bind URLs (best-effort; actual bind done in caller)
    bind = f"http://{cfg.web.bind_host}:{cfg.web.bind_port}/"
    if cfg.web.bind_host == "127.0.0.1":
        app.logger.warning("Web UI bound to 127.0.0.1; remote access will not work")
    app.logger.info("Web UI on %s (token at /opt/momo/.momo_ui_token)", bind)
    return app


