from __future__ import annotations

import inspect
from typing import Any, NamedTuple, get_type_hints

from moduleanalyzer.src.core.utils.async_wrapper_type_helper import (
    try_unwrap_async_annotation,
)


class MethodCompletionFacts(NamedTuple):
    is_async_call: bool
    has_deferred_return: bool


def _resolve_return_annotation(method: Any) -> Any:
    try:
        return get_type_hints(method).get("return")
    except Exception:
        return getattr(method, "__annotations__", {}).get("return")


def analyze(method: Any) -> MethodCompletionFacts:
    is_async_call = inspect.iscoroutinefunction(method) or inspect.isasyncgenfunction(
        method
    )
    return_annotation = _resolve_return_annotation(method)
    has_deferred = (
        try_unwrap_async_annotation(return_annotation) is not None or is_async_call
    )
    return MethodCompletionFacts(is_async_call, has_deferred)
