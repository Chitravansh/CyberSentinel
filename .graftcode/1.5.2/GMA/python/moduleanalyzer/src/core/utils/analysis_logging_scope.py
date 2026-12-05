"""Async-local scope to suppress GMA telemetry during AnalyzeLocal."""

from __future__ import annotations

import logging
from contextlib import contextmanager
from contextvars import ContextVar, Token
from typing import Iterator

_suppress: ContextVar[bool] = ContextVar("gma_analysis_logging_suppressed", default=False)


def is_analysis_logging_suppressed() -> bool:
    return _suppress.get()


@contextmanager
def suppress_analysis_logging() -> Iterator[None]:
    token: Token[bool] = _suppress.set(True)
    logging.disable(logging.CRITICAL)
    try:
        yield
    finally:
        logging.disable(logging.NOTSET)
        _suppress.reset(token)
