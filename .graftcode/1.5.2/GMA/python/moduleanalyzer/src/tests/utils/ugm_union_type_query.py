"""Query TYPE_USAGE_UNION nodes from analyzed UGM libraries (integration tests)."""

from __future__ import annotations

from typing import Any, Callable

from graftcode_protocol.enums.is_nullable import IsNullable
from graftcode_protocol.enums.unified_graft_model_type import UnifiedGraftModelType
from graftcode_protocol.models.unified_graft_model import UnifiedGraftModel

UnionSummary = dict[str, Any]


def _walk(node: UnifiedGraftModel, visitor: Callable[[UnifiedGraftModel], None]) -> None:
    visitor(node)
    for child in node.get_payload() or []:
        if isinstance(child, UnifiedGraftModel):
            _walk(child, visitor)


def count_type_usage_union_nodes(root: UnifiedGraftModel) -> int:
    count = 0

    def visitor(n: UnifiedGraftModel) -> None:
        nonlocal count
        if n.graft_model_type == UnifiedGraftModelType.TYPE_USAGE_UNION:
            count += 1

    _walk(root, visitor)
    return count


def _read_primitive_name(member: UnifiedGraftModel) -> str | None:
    if member.graft_model_type == UnifiedGraftModelType.TYPE_USAGE_PRIMITIVE:
        payload = member.get_payload()
        return str(payload[2]) if len(payload) > 2 else None
    if member.graft_model_type == UnifiedGraftModelType.TYPE_USAGE:
        inner = member.get_payload()[0] if member.get_payload() else None
        if isinstance(inner, UnifiedGraftModel):
            return _read_primitive_name(inner)
    return None


def read_union_from_type_usage(type_usage: UnifiedGraftModel) -> UnionSummary | None:
    if type_usage.graft_model_type != UnifiedGraftModelType.TYPE_USAGE:
        return None
    inner = type_usage.get_payload()[0]
    if not isinstance(inner, UnifiedGraftModel):
        return None
    if inner.graft_model_type != UnifiedGraftModelType.TYPE_USAGE_UNION:
        return None
    names: list[str] = []
    for member in inner.get_payload()[1:]:
        if not isinstance(member, UnifiedGraftModel):
            continue
        name = _read_primitive_name(member)
        if name:
            names.append(name)
    return {
        "is_nullable": IsNullable(inner.get_payload()[0]),
        "member_type_names": names,
    }


def find_type_def(library: UnifiedGraftModel, class_name: str) -> UnifiedGraftModel:
    for item in library.get_payload()[5:]:
        if (
            isinstance(item, UnifiedGraftModel)
            and item.graft_model_type == UnifiedGraftModelType.TYPE_DEF
            and str(item.get_payload()[1]) == class_name
        ):
            return item
    raise AssertionError(f"TYPE_DEF not found: {class_name}")


def find_instance_method_parameter_union(
    library: UnifiedGraftModel,
    class_name: str,
    method_name: str,
    parameter_name: str,
) -> UnionSummary | None:
    type_def = find_type_def(library, class_name)
    for item in type_def.get_payload():
        if (
            not isinstance(item, UnifiedGraftModel)
            or item.graft_model_type != UnifiedGraftModelType.INSTANCE_METHOD
            or str(item.get_payload()[0]) != method_name
        ):
            continue
        params_array = next(
            (
                p
                for p in item.get_payload()
                if isinstance(p, UnifiedGraftModel)
                and p.graft_model_type == UnifiedGraftModelType.PARAMETERS_ARRAY
            ),
            None,
        )
        if params_array is None:
            return None
        for param in params_array.get_payload():
            if (
                not isinstance(param, UnifiedGraftModel)
                or param.graft_model_type != UnifiedGraftModelType.PARAMETER
                or str(param.get_payload()[1]) != parameter_name
            ):
                continue
            type_usage = param.get_payload()[0]
            if isinstance(type_usage, UnifiedGraftModel):
                return read_union_from_type_usage(type_usage)
    return None


def find_instance_method_return_union(
    library: UnifiedGraftModel, class_name: str, method_name: str
) -> UnionSummary | None:
    type_def = find_type_def(library, class_name)
    for item in type_def.get_payload():
        if (
            isinstance(item, UnifiedGraftModel)
            and item.graft_model_type == UnifiedGraftModelType.INSTANCE_METHOD
            and str(item.get_payload()[0]) == method_name
        ):
            type_usage = item.get_payload()[1]
            if isinstance(type_usage, UnifiedGraftModel):
                return read_union_from_type_usage(type_usage)
    return None