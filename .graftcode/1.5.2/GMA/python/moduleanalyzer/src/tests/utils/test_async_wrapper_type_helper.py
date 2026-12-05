from __future__ import annotations

from typing import Awaitable, Coroutine

from moduleanalyzer.src.core.utils.async_wrapper_type_helper import try_unwrap_async_annotation


def test_unwraps_coroutine_inner_type() -> None:
    inner = try_unwrap_async_annotation(Coroutine[None, None, str])
    assert inner is str


def test_unwraps_awaitable_generic() -> None:
    inner = try_unwrap_async_annotation(Awaitable[int])
    assert inner is int


def test_non_wrapper_returns_none() -> None:
    assert try_unwrap_async_annotation(str) is None
