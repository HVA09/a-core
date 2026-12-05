from __future__ import annotations

import asyncio


class MockProvider:
    provider_id = "mock"

    def __init__(self, latency_ms: int = 0, prefix: str = "mock") -> None:
        self._latency_ms = latency_ms
        self._prefix = prefix

    async def generate(self, model: str, prompt: str) -> str:
        await asyncio.sleep(self._latency_ms / 1000)
        return f"{self._prefix}:{len(prompt)}"
