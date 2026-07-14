"""Tests for the EventBus (roadmap task 4.5).

Covers dispatch, priority, once-handlers, error isolation, and the specific
snapshot-iteration fix (un/subscribing during dispatch must not crash).
"""
from __future__ import annotations

import pytest

from momo.core.events import EventBus, EventType


@pytest.mark.asyncio
async def test_emit_and_dispatch():
    bus = EventBus()
    seen = []

    async def handler(event):
        seen.append(event.data)

    bus.subscribe(EventType.AP_DISCOVERED, handler)
    await bus._dispatch(  # dispatch directly to avoid running the loop task
        _event(EventType.AP_DISCOVERED, "ap1")
    )
    assert seen == ["ap1"]


@pytest.mark.asyncio
async def test_priority_order():
    bus = EventBus()
    order = []

    async def low(event):
        order.append("low")

    async def high(event):
        order.append("high")

    bus.subscribe(EventType.AP_DISCOVERED, low, priority=200)
    bus.subscribe(EventType.AP_DISCOVERED, high, priority=1)
    await bus._dispatch(_event(EventType.AP_DISCOVERED))
    assert order == ["high", "low"]


@pytest.mark.asyncio
async def test_once_handler_removed():
    bus = EventBus()
    calls = []

    async def handler(event):
        calls.append(1)

    bus.subscribe(EventType.AP_DISCOVERED, handler, once=True)
    await bus._dispatch(_event(EventType.AP_DISCOVERED))
    await bus._dispatch(_event(EventType.AP_DISCOVERED))
    assert calls == [1]  # only fired once


@pytest.mark.asyncio
async def test_error_isolation():
    bus = EventBus()
    survived = []

    async def bad(event):
        raise RuntimeError("boom")

    async def good(event):
        survived.append(True)

    bus.subscribe(EventType.AP_DISCOVERED, bad, priority=1)
    bus.subscribe(EventType.AP_DISCOVERED, good, priority=2)
    await bus._dispatch(_event(EventType.AP_DISCOVERED))
    assert survived == [True]
    assert bus.get_stats()["handler_errors"] == 1


@pytest.mark.asyncio
async def test_unsubscribe_during_dispatch_does_not_crash():
    """The snapshot-iteration fix: a handler unsubscribing another mid-dispatch is safe."""
    bus = EventBus()
    fired = []

    async def second(event):
        fired.append("second")

    async def first(event):
        fired.append("first")
        bus.unsubscribe(EventType.AP_DISCOVERED, second)  # mutate during iteration

    bus.subscribe(EventType.AP_DISCOVERED, first, priority=1)
    bus.subscribe(EventType.AP_DISCOVERED, second, priority=2)

    # Must not raise despite the mid-dispatch mutation.
    await bus._dispatch(_event(EventType.AP_DISCOVERED))
    assert "first" in fired


def _event(event_type, data=None):
    from momo.core.events import Event

    return Event(type=event_type, data=data, source="test")
