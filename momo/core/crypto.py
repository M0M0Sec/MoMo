"""At-rest encryption for sensitive captured data (roadmap task 1.5).

Captured credentials and handshakes are written to the offline sync queue on disk.
DataCipher wraps them with Fernet (AES-128-CBC + HMAC) keyed from a per-device key
file (mode 0600).

Threat model: this protects the on-disk data against SD-card theft, backups, and
world-readable files — NOT against an attacker who already has root and can read the
key file alongside the data. If the `cryptography` package is unavailable the cipher
degrades to passthrough with a one-time warning rather than crashing the service.
"""
from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger(__name__)

_DEFAULT_KEY_PATH = Path("/opt/momo/.momo_data_key")


class DataCipher:
    """Symmetric encrypt/decrypt for at-rest sensitive strings."""

    def __init__(self, key_path: Path | str = _DEFAULT_KEY_PATH) -> None:
        self.key_path = Path(key_path)
        self._fernet = self._load()

    def _load(self):
        try:
            from cryptography.fernet import Fernet
        except Exception:  # pragma: no cover - depends on install
            logger.warning(
                "cryptography not installed — sensitive data will be stored UNENCRYPTED"
            )
            return None
        return Fernet(self._read_or_create_key(Fernet))

    def _read_or_create_key(self, fernet_cls) -> bytes:
        try:
            if self.key_path.exists():
                existing = self.key_path.read_bytes().strip()
                if existing:
                    return existing
        except OSError:
            pass

        key = fernet_cls.generate_key()
        try:
            self.key_path.parent.mkdir(parents=True, exist_ok=True)
            self.key_path.write_bytes(key)
            self.key_path.chmod(0o600)
        except OSError as exc:  # pragma: no cover - depends on fs permissions
            logger.warning(
                "Could not persist data key at %s: %s (using an ephemeral key)",
                self.key_path, exc,
            )
        return key

    @property
    def enabled(self) -> bool:
        """True when real encryption is active (cryptography available)."""
        return self._fernet is not None

    def encrypt(self, plaintext: str) -> str:
        if self._fernet is None:
            return plaintext
        return self._fernet.encrypt(plaintext.encode()).decode()

    def decrypt(self, token: str) -> str:
        """Decrypt a token; transparently pass through legacy plaintext rows."""
        if self._fernet is None:
            return token
        try:
            return self._fernet.decrypt(token.encode()).decode()
        except Exception:
            # Row written before encryption was enabled (plaintext JSON) — return as-is.
            return token
