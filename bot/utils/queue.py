from __future__ import annotations

import asyncio
from typing import Awaitable, Callable


class EventQueue:
    def __init__(self, callback: Callable[[str, dict], Awaitable[None]], interval: float = 1.2) -> None:
        self._queue: asyncio.Queue[tuple[str, dict]] = asyncio.Queue()
        self._callback = callback
        self._interval = interval
        self._running = False

    async def put(self, channel_key: str, event: dict) -> None:
        await self._queue.put((channel_key, event))

    async def start(self) -> None:
        self._running = True
        while self._running:
            try:
                channel_key, event = await asyncio.wait_for(self._queue.get(), timeout=0.5)
            except asyncio.TimeoutError:
                continue
            try:
                await self._callback(channel_key, event)
            except Exception:
                pass  # callback is responsible for its own error handling
            await asyncio.sleep(self._interval)

    def stop(self) -> None:
        self._running = False
