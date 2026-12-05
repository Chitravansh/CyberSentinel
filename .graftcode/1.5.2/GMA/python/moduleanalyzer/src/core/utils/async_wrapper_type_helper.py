from __future__ import annotations

from typing import Any, get_args, get_origin

_ASYNC_WRAPPER_ORIGINS = frozenset(
    {
        "Coroutine",
        "Awaitable",
        "Future",
    }
)


def try_unwrap_async_annotation(analyzed_type: Any) -> Any | None:
    """Returns inner type when annotation is an async wrapper generic, else None."""
    origin = get_origin(analyzed_type)
    if origin is None:
        return None

    origin_name = getattr(origin, "__name__", str(origin))
    if origin_name not in _ASYNC_WRAPPER_ORIGINS:
        return None

    args = get_args(analyzed_type)
    if not args:
        return None

    if origin_name == "Coroutine":
        inner = args[-1]
    else:
        inner = args[0]

    nested = try_unwrap_async_annotation(inner)
    return nested if nested is not None else inner
