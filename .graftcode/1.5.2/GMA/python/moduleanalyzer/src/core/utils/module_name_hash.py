"""Deterministic MODULE_HASH string for TYPE_DEF payload (aligned with PHP/Ruby crc32)."""

from __future__ import annotations

import zlib


def module_name_hash(module_name: str | None) -> str:
    """Return MODULE_HASH as a decimal string, or ``null`` when the name is missing."""
    if not module_name:
        return "null"
    return str(zlib.crc32(module_name.encode("utf-8")) & 0xFFFFFFFF)