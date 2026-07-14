"""Tests for at-rest encryption of sensitive data (roadmap task 1.5)."""
from __future__ import annotations

import json
import sqlite3

import pytest

from momo.core.crypto import DataCipher


class TestDataCipher:
    def test_roundtrip(self, tmp_path):
        cipher = DataCipher(tmp_path / ".key")
        token = cipher.encrypt("s3cret-password")
        assert cipher.decrypt(token) == "s3cret-password"

    def test_ciphertext_differs_from_plaintext(self, tmp_path):
        cipher = DataCipher(tmp_path / ".key")
        token = cipher.encrypt("hunter2")
        if cipher.enabled:
            assert "hunter2" not in token

    def test_key_file_is_owner_only(self, tmp_path):
        key_path = tmp_path / ".key"
        cipher = DataCipher(key_path)
        if cipher.enabled:
            assert key_path.exists()
            assert (key_path.stat().st_mode & 0o777) == 0o600

    def test_persistent_key_reused(self, tmp_path):
        key_path = tmp_path / ".key"
        token = DataCipher(key_path).encrypt("abc")
        # A fresh cipher loading the same key file must decrypt the old token.
        assert DataCipher(key_path).decrypt(token) == "abc"

    def test_legacy_plaintext_passthrough(self, tmp_path):
        """Rows written before encryption (plain JSON) must still be readable."""
        cipher = DataCipher(tmp_path / ".key")
        legacy = json.dumps({"user": "admin"})
        assert cipher.decrypt(legacy) == legacy


@pytest.mark.asyncio
class TestOfflineQueueEncryption:
    async def test_credential_encrypted_on_disk(self, tmp_path):
        from momo.infrastructure.nexus.offline_queue import OfflineQueue

        db_path = tmp_path / "queue.db"
        queue = OfflineQueue(db_path=db_path)
        await queue.initialize()
        await queue.enqueue_credential(
            ssid="FreeWiFi",
            client_mac="AA:BB:CC:DD:EE:FF",
            username="victim",
            password="TopSecret123",
        )

        # Read the raw column straight from SQLite — the secret must not be plaintext.
        raw = sqlite3.connect(str(db_path)).execute(
            "SELECT data FROM queue"
        ).fetchone()[0]
        if queue._cipher.enabled:
            assert "TopSecret123" not in raw

        # But the queue API decrypts it transparently.
        items = await queue.get_pending()
        assert items[0].data["password"] == "TopSecret123"
        await queue.close()

    async def test_db_file_is_owner_only(self, tmp_path):
        from momo.infrastructure.nexus.offline_queue import OfflineQueue

        db_path = tmp_path / "queue.db"
        queue = OfflineQueue(db_path=db_path)
        await queue.initialize()
        assert (db_path.stat().st_mode & 0o777) == 0o600
        await queue.close()
