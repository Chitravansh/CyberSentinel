from __future__ import annotations

from typing import Any

from graftcode_protocol.enums.runtime_name import RuntimeName
from graftcode_protocol.enums.unified_graft_model_type import UnifiedGraftModelType
from graftcode_protocol.models.unified_graft_model import UnifiedGraftModel

from moduleanalyzer.src.core.utils.method_completion_analyzer_helper import analyze


class SharedMethodCompletionAnalyzerHandler:
    @staticmethod
    def append_to_payload_if_needed(
        analyzed_method: Any, command: UnifiedGraftModel
    ) -> UnifiedGraftModel:
        facts = analyze(analyzed_method)
        if not facts.is_async_call and not facts.has_deferred_return:
            return command

        completion = UnifiedGraftModel(
            RuntimeName.Python,
            UnifiedGraftModelType.METHOD_COMPLETION,
            [facts.is_async_call, facts.has_deferred_return],
        )
        return command.add_arg_to_payload(completion)
