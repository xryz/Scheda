"""Async bridge for ClearText stdlib: run callback references concurrently via asyncio.

ClearText functions stay synchronous; `run_tasks_together` schedules them as asyncio
tasks (each callback runs in a worker thread via asyncio.to_thread) and returns their
results in input order. This gives an asyncio-based concurrent path without changing the
language's syntax.
"""
from __future__ import annotations

import asyncio
from typing import Any, Callable, Iterable


async def _invoke(callback: Callable[[], Any]) -> Any:
    return await asyncio.to_thread(callback)


def run_tasks_together(callbacks: Iterable[Callable[[], Any]]) -> list[Any]:
    items = list(callbacks)

    async def runner() -> list[Any]:
        return list(await asyncio.gather(*(_invoke(cb) for cb in items)))

    return asyncio.run(runner())
