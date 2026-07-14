"""Tests for plugin-loading hardening (roadmap task 4.8).

discover() executes every .py it finds. A world-writable plugin directory/file is a
local privilege-escalation vector, so those must be refused.
"""
from __future__ import annotations

import os
import stat

import pytest

from momo.core.plugin import PluginManager, _is_world_writable

PLUGIN_SRC = '''
from momo.core.plugin import BasePlugin, PluginMetadata, PluginType


class SamplePlugin(BasePlugin):
    @staticmethod
    def metadata() -> PluginMetadata:
        return PluginMetadata(name="sample_sec_test", version="1.0", author="t",
                              description="d", plugin_type=PluginType.UTILITY)

    async def on_start(self): ...
    async def on_stop(self): ...
'''


@pytest.fixture
def plugin_dir(tmp_path):
    d = tmp_path / "plugins"
    d.mkdir()
    (d / "sample.py").write_text(PLUGIN_SRC)
    return d


def test_is_world_writable(tmp_path):
    f = tmp_path / "f.py"
    f.write_text("x = 1")
    f.chmod(0o644)
    assert _is_world_writable(f) is False
    f.chmod(0o646)  # add o+w
    assert _is_world_writable(f) is True


def test_normal_directory_loads(plugin_dir):
    count = PluginManager().discover(plugin_dir)
    assert count >= 1


def test_world_writable_directory_refused(plugin_dir):
    plugin_dir.chmod(0o777)  # world-writable dir
    count = PluginManager().discover(plugin_dir)
    assert count == 0


def test_world_writable_file_skipped(plugin_dir):
    # Keep the dir safe but make the individual file world-writable.
    os.chmod(plugin_dir, 0o755)
    (plugin_dir / "sample.py").chmod(0o666)
    count = PluginManager().discover(plugin_dir)
    assert count == 0
