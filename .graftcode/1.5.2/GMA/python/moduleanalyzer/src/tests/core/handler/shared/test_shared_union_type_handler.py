"""Unit tests for TYPE_USAGE_UNION encoding in GMA Python."""

from typing import Union

import pytest

from graftcode_protocol.enums.is_nullable import IsNullable
from graftcode_protocol.enums.runtime_name import RuntimeName
from graftcode_protocol.enums.unified_graft_model_type import UnifiedGraftModelType
from graftcode_protocol.models.unified_graft_model import UnifiedGraftModel

from moduleanalyzer.src.core.handler.handlers import Handlers
from moduleanalyzer.src.core.handler.shared.shared_union_type_handler import (
    SharedUnionTypeHandler,
    UnionTypeAnalyzeInput,
)


@pytest.fixture
def handlers() -> Handlers:
    return Handlers()


@pytest.fixture
def union_handler() -> SharedUnionTypeHandler:
    return SharedUnionTypeHandler()


@pytest.fixture
def parent_command() -> UnifiedGraftModel:
    return UnifiedGraftModel(RuntimeName.Python, UnifiedGraftModelType.TYPE_DEF, [])


def test_builds_union_payload_with_members(
    union_handler: SharedUnionTypeHandler,
    handlers: Handlers,
    parent_command: UnifiedGraftModel,
) -> None:
    result = union_handler.generate_unified_graft_model(
        UnionTypeAnalyzeInput(IsNullable.FALSE, [str, int]),
        parent_command=parent_command,
        handlers=handlers,
    )

    assert result.graft_model_type == UnifiedGraftModelType.TYPE_USAGE_UNION
    assert result.payload[0] == IsNullable.FALSE.value
    assert len(result.payload) == 3


def test_union_nullable_flag_on_union_node(
    union_handler: SharedUnionTypeHandler,
    handlers: Handlers,
    parent_command: UnifiedGraftModel,
) -> None:
    result = union_handler.generate_unified_graft_model(
        UnionTypeAnalyzeInput(IsNullable.TRUE, [str, int]),
        parent_command=parent_command,
        handlers=handlers,
    )

    assert result.payload[0] == IsNullable.TRUE.value
    assert len(result.payload) == 3


def test_integration_union_types_via_shared_type_handler(
    handlers: Handlers,
) -> None:
    from moduleanalyzer.src.core.handler.shared.shared_type_handler import SharedTypeHandler

    handler = SharedTypeHandler()
    wrapper = handler.generate_unified_graft_model(Union[str, int], None, handlers)
    nested = wrapper.payload[0]

    assert nested.graft_model_type == UnifiedGraftModelType.TYPE_USAGE_UNION
    assert nested.payload[0] == IsNullable.FALSE.value