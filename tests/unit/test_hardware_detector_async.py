"""Tests for the non-blocking subprocess conversion in HardwareDetector (roadmap 4.1).

The real detection path used blocking subprocess.run inside async methods, freezing the
event loop. It now uses asyncio.create_subprocess_exec via _run_cmd. These tests drive
the converted path with a fake process.
"""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from momo.infrastructure.hardware.hardware_detector import HardwareDetector, _run_cmd


class _FakeProc:
    def __init__(self, stdout: bytes = b"", returncode: int = 0):
        self._stdout = stdout
        self.returncode = returncode

    async def communicate(self):
        return (self._stdout, b"")

    def kill(self):
        pass

    async def wait(self):
        return 0


@pytest.mark.asyncio
async def test_run_cmd_returns_rc_and_stdout():
    with patch("asyncio.create_subprocess_exec",
               AsyncMock(return_value=_FakeProc(b"hello\n", 0))):
        rc, out = await _run_cmd(["echo", "hello"])
    assert rc == 0
    assert out.strip() == "hello"


@pytest.mark.asyncio
async def test_get_usb_devices_parses_lsusb():
    lsusb = b"Bus 001 Device 003: ID 0bda:2838 Realtek RTL2838\n"
    with patch("asyncio.create_subprocess_exec",
               AsyncMock(return_value=_FakeProc(lsusb, 0))):
        devices = await HardwareDetector()._get_usb_devices()
    assert devices
    assert devices[0][0] == "0bda:2838"


@pytest.mark.asyncio
async def test_run_cmd_timeout_returns_error():
    async def _hang():
        import asyncio
        await asyncio.sleep(10)

    proc = _FakeProc()
    proc.communicate = _hang  # type: ignore[assignment]
    with patch("asyncio.create_subprocess_exec", AsyncMock(return_value=proc)):
        rc, out = await _run_cmd(["sleep", "10"], timeout=0.01)
    assert rc == 1
    assert out == ""
