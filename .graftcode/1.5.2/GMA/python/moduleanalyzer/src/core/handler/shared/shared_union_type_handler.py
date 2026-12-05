"""TYPE_USAGE_UNION payload: [IS_NULLABLE, ...TYPE_USAGE_NODE[]]."""

from typing import Any

from graftcode_protocol.enums.is_nullable import IsNullable
from graftcode_protocol.enums.runtime_name import RuntimeName
from graftcode_protocol.enums.unified_graft_model_type import UnifiedGraftModelType
from graftcode_protocol.models.unified_graft_model import UnifiedGraftModel

from moduleanalyzer.src.core.handler.shared.shared_type_handler import SharedTypeHandler


class UnionTypeAnalyzeInput:
    def __init__(self, union_is_nullable: IsNullable, member_types: list[type]):
        self.union_is_nullable = union_is_nullable
        self.member_types = member_types


class SharedUnionTypeHandler(SharedTypeHandler):
    def generate_unified_graft_model(
        self,
        analyzed_object: UnionTypeAnalyzeInput,
        parent_command: UnifiedGraftModel,
        handlers: dict[str, Any],
    ) -> UnifiedGraftModel:
        command = UnifiedGraftModel(
            RuntimeName.Python, UnifiedGraftModelType.TYPE_USAGE_UNION, []
        )
        command = command.add_arg_to_payload(analyzed_object.union_is_nullable)
        type_handler = handlers.shared_handler.get(UnifiedGraftModelType.TYPE_USAGE)
        for member_type in analyzed_object.member_types:
            if type_handler and hasattr(type_handler, "_generate_unified_graft_model_for_type"):
                member_node = type_handler._generate_unified_graft_model_for_type(
                    member_type, parent_command, handlers, IsNullable.FALSE
                )
            else:
                member_node = UnifiedGraftModel(
                    RuntimeName.Python,
                    UnifiedGraftModelType.TYPE_USAGE_PRIMITIVE,
                    [],
                )
            command = command.add_arg_to_payload(member_node)
        return command
