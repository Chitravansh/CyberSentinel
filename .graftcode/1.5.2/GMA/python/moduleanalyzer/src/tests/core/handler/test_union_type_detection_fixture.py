"""GMA analyzes union_type_detection fixture and detects TYPE_USAGE_UNION from source."""

from __future__ import annotations

from pathlib import Path

import pytest
from graftcode_protocol.enums.is_nullable import IsNullable
from graftcode_protocol.enums.unified_graft_model_type import UnifiedGraftModelType
from graftcode_protocol.protocol.deserializers.unified_graft_model_deserializer import (
    UnifiedGraftModelDeserializer,
)

from moduleanalyzer.src.core.handler.module_analyzer_local import PythonModuleAnalyzerLocal
from moduleanalyzer.src.tests.utils.ugm_union_type_query import (
    count_type_usage_union_nodes,
    find_instance_method_parameter_union,
    find_instance_method_return_union,
)

FIXTURE_DIR = Path(__file__).resolve().parents[4] / "test_fixtures" / "union_type_detection"


@pytest.fixture
def analyzer() -> PythonModuleAnalyzerLocal:
    return PythonModuleAnalyzerLocal()


def test_analyze_local_detects_unions_from_python_source(
    analyzer: PythonModuleAnalyzerLocal,
) -> None:
    analyzed_bytes = analyzer.analyze_local(str(FIXTURE_DIR))
    library = UnifiedGraftModelDeserializer(analyzed_bytes, len(analyzed_bytes)).deserialize()

    assert library.graft_model_type == UnifiedGraftModelType.LIBRARY
    assert count_type_usage_union_nodes(library) >= 2

    pair = find_instance_method_parameter_union(
        library, "UnionDetectionSamples", "accept_pair", "value"
    )
    assert pair is not None
    assert pair["is_nullable"] == IsNullable.FALSE
    assert "str" in pair["member_type_names"]
    assert "int" in pair["member_type_names"]

    pick = find_instance_method_return_union(
        library, "UnionDetectionSamples", "pick_value"
    )
    assert pick is not None
    assert "str" in pick["member_type_names"]
    assert "bool" in pick["member_type_names"]