from __future__ import annotations

import asyncio
from typing import Awaitable

from moduleanalyzer.src.core.utils.method_completion_analyzer_helper import analyze


def sync_add(a: int, b: int) -> int:
    return a + b


async def async_fetch() -> str:
    return "ok"


def returns_awaitable() -> Awaitable[int]:
    async def inner() -> int:
        return 1

    return inner()


def test_sync_method_has_no_completion_facts() -> None:
    facts = analyze(sync_add)
    assert facts.is_async_call is False
    assert facts.has_deferred_return is False


def test_async_def_sets_both_flags() -> None:
    facts = analyze(async_fetch)
    assert facts.is_async_call is True
    assert facts.has_deferred_return is True


def test_awaitable_return_type_sets_deferred_return() -> None:
    facts = analyze(returns_awaitable)
    assert facts.is_async_call is False
    assert facts.has_deferred_return is True
