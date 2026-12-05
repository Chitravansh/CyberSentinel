from __future__ import annotations

import io
import struct
from typing import Any, List

from graftcode_protocol.enums.graft_code_primitive_type import (
    GraftCodePrimitiveType,
)
from graftcode_protocol.enums.string_encoding_mode import (
    StringEncodingMode,
)
from graftcode_protocol.models.unified_graft_model import UnifiedGraftModel

_INT32_MIN = -(2**31)
_INT32_MAX = 2**31
_INT64_MIN = -(2**63)
_INT64_MAX = 2**63


def _write_fixed_primitive(
    ms: io.BytesIO,
    primitive_type: GraftCodePrimitiveType,
    pack_format: str,
    value: Any,
) -> None:
    payload = struct.pack(pack_format, value)
    ms.write(bytes([primitive_type.value, len(payload)]))
    ms.write(payload)


class TypeSerializer:

    @staticmethod
    def serialize_primitive(payload_item: Any) -> List[int]:
        buf = io.BytesIO()
        TypeSerializer.write_primitive(buf, payload_item)
        return list(buf.getvalue())

    @staticmethod
    def write_primitive(ms: io.BytesIO, payload_item: Any) -> None:
        if payload_item is None:
            TypeSerializer.write_none(ms)
            return
        if isinstance(payload_item, bool):
            TypeSerializer.write_bool(ms, payload_item)
            return
        if isinstance(payload_item, int):
            if _INT32_MIN <= payload_item < _INT32_MAX:
                TypeSerializer.write_int(ms, payload_item)
            elif _INT64_MIN <= payload_item < _INT64_MAX:
                TypeSerializer.write_longlong(ms, payload_item)
            else:
                TypeSerializer.write_ullong(ms, payload_item)
            return
        if isinstance(payload_item, float):
            TypeSerializer.write_double(ms, payload_item)
            return
        if isinstance(payload_item, str):
            TypeSerializer.write_string(ms, payload_item)
            return
        raise Exception(
            "Python: Type serialization not supported for type: "
            + str(type(payload_item))
        )

    @staticmethod
    def serialize_none() -> List[int]:
        buf = io.BytesIO()
        TypeSerializer.write_none(buf)
        return list(buf.getvalue())

    @staticmethod
    def write_none(ms: io.BytesIO) -> None:
        payload = b"\x00"
        ms.write(bytes([GraftCodePrimitiveType.NULL.value, len(payload)]))
        ms.write(payload)

    @staticmethod
    def serialize_command(command: UnifiedGraftModel) -> List[int]:
        buf = io.BytesIO()
        TypeSerializer.write_command(buf, command)
        return list(buf.getvalue())

    @staticmethod
    def write_command(ms: io.BytesIO, command: UnifiedGraftModel) -> None:
        ms.write(bytes([GraftCodePrimitiveType.GRAFT_MODEL.value]))
        ms.write(struct.pack("<i", len(command.payload)))
        ms.write(
            bytes([command.runtime_name.value, command.graft_model_type.value])
        )

    @staticmethod
    def serialize_string(string_value: str) -> List[int]:
        buf = io.BytesIO()
        TypeSerializer.write_string(buf, string_value)
        return list(buf.getvalue())

    @staticmethod
    def write_string(ms: io.BytesIO, string_value: str) -> None:
        encoded = string_value.encode("utf-8")
        ms.write(
            bytes(
                [
                    GraftCodePrimitiveType.STRING.value,
                    StringEncodingMode.UTF8.value,
                ]
            )
        )
        ms.write(struct.pack("<i", len(encoded)))
        ms.write(encoded)

    @staticmethod
    def serialize_int(int_value: int) -> List[int]:
        buf = io.BytesIO()
        TypeSerializer.write_int(buf, int_value)
        return list(buf.getvalue())

    @staticmethod
    def write_int(ms: io.BytesIO, int_value: int) -> None:
        _write_fixed_primitive(
            ms, GraftCodePrimitiveType.INTEGER, "<i", int_value
        )

    @staticmethod
    def serialize_bool(bool_value: bool) -> List[int]:
        buf = io.BytesIO()
        TypeSerializer.write_bool(buf, bool_value)
        return list(buf.getvalue())

    @staticmethod
    def write_bool(ms: io.BytesIO, bool_value: bool) -> None:
        _write_fixed_primitive(
            ms, GraftCodePrimitiveType.BOOLEAN, "?", bool_value
        )

    @staticmethod
    def serialize_float(float_value: float) -> List[int]:
        buf = io.BytesIO()
        TypeSerializer.write_float(buf, float_value)
        return list(buf.getvalue())

    @staticmethod
    def write_float(ms: io.BytesIO, float_value: float) -> None:
        _write_fixed_primitive(
            ms, GraftCodePrimitiveType.FLOAT, "<f", float_value
        )

    @staticmethod
    def serialize_byte(bytes_value: int) -> List[int]:
        buf = io.BytesIO()
        TypeSerializer.write_byte(buf, bytes_value)
        return list(buf.getvalue())

    @staticmethod
    def write_byte(ms: io.BytesIO, bytes_value: int) -> None:
        _write_fixed_primitive(
            ms, GraftCodePrimitiveType.BYTE, "<B", bytes_value
        )

    @staticmethod
    def serialize_char(char_value: int) -> List[int]:
        buf = io.BytesIO()
        TypeSerializer.write_char(buf, char_value)
        return list(buf.getvalue())

    @staticmethod
    def write_char(ms: io.BytesIO, char_value: int) -> None:
        _write_fixed_primitive(
            ms, GraftCodePrimitiveType.CHAR, "<b", char_value
        )

    @staticmethod
    def serialize_longlong(longlong_value: int) -> List[int]:
        buf = io.BytesIO()
        TypeSerializer.write_longlong(buf, longlong_value)
        return list(buf.getvalue())

    @staticmethod
    def write_longlong(ms: io.BytesIO, longlong_value: int) -> None:
        _write_fixed_primitive(
            ms, GraftCodePrimitiveType.LONG, "<q", longlong_value
        )

    @staticmethod
    def serialize_double(double_value: float) -> List[int]:
        buf = io.BytesIO()
        TypeSerializer.write_double(buf, double_value)
        return list(buf.getvalue())

    @staticmethod
    def write_double(ms: io.BytesIO, double_value: float) -> None:
        _write_fixed_primitive(
            ms, GraftCodePrimitiveType.DOUBLE, "<d", double_value
        )

    @staticmethod
    def serialize_ullong(unsigned_longlong_value: int) -> List[int]:
        buf = io.BytesIO()
        TypeSerializer.write_ullong(buf, unsigned_longlong_value)
        return list(buf.getvalue())

    @staticmethod
    def write_ullong(ms: io.BytesIO, unsigned_longlong_value: int) -> None:
        _write_fixed_primitive(
            ms,
            GraftCodePrimitiveType.UNSIGNED_LONG_LONG,
            "<Q",
            unsigned_longlong_value,
        )

    @staticmethod
    def serialize_uint(unsigned_int_value: int) -> List[int]:
        buf = io.BytesIO()
        TypeSerializer.write_uint(buf, unsigned_int_value)
        return list(buf.getvalue())

    @staticmethod
    def write_uint(ms: io.BytesIO, unsigned_int_value: int) -> None:
        _write_fixed_primitive(
            ms,
            GraftCodePrimitiveType.UNSIGNED_INTEGER,
            "<I",
            unsigned_int_value,
        )
