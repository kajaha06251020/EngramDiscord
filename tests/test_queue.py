import asyncio
import pytest
from unittest.mock import AsyncMock
from bot.utils.queue import EventQueue


class TestEventQueue:
    @pytest.mark.asyncio
    async def test_enqueue_and_process(self):
        callback = AsyncMock()
        q = EventQueue(callback=callback, interval=0.05)
        task = asyncio.create_task(q.start())
        try:
            await q.put("channel_1", {"event": "push"})
            await asyncio.sleep(0.15)
            callback.assert_called_once_with("channel_1", {"event": "push"})
        finally:
            q.stop()
            await task

    @pytest.mark.asyncio
    async def test_multiple_events(self):
        callback = AsyncMock()
        q = EventQueue(callback=callback, interval=0.05)
        task = asyncio.create_task(q.start())
        try:
            await q.put("ch", {"n": 1})
            await q.put("ch", {"n": 2})
            await q.put("ch", {"n": 3})
            await asyncio.sleep(0.3)
            assert callback.call_count == 3
        finally:
            q.stop()
            await task

    @pytest.mark.asyncio
    async def test_stop_gracefully(self):
        callback = AsyncMock()
        q = EventQueue(callback=callback, interval=0.05)
        task = asyncio.create_task(q.start())
        await asyncio.sleep(0.05)  # let start() begin running
        q.stop()
        await task
