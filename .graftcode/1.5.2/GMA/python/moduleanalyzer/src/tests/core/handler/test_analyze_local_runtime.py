import importlib.util
import os
import sys

import pytest
from graftcode_protocol.enums.unified_graft_model_type import UnifiedGraftModelType
from graftcode_protocol.models.unified_graft_model import UnifiedGraftModel
from graftcode_protocol.protocol.deserializers.unified_graft_model_deserializer import (
    UnifiedGraftModelDeserializer,
)

from moduleanalyzer.src.core.handler.module_analyzer_local import (
    PythonModuleAnalyzerLocal,
)


class AnalyzeLocalRuntimeMarker:
    pass


def test_analyze_local_runtime_uses_project_directory(monkeypatch):
    captured = {}

    def fake_analyze_local(
        self,
        source_path,
        type_filter="",
        method_filter="",
        trace_id="",
        parent_trace_id="",
    ):
        captured["source_path"] = source_path
        captured["type_filter"] = type_filter
        captured["method_filter"] = method_filter
        return b"ok"

    monkeypatch.setattr(PythonModuleAnalyzerLocal, "analyze_local", fake_analyze_local)
    full_name = f"{AnalyzeLocalRuntimeMarker.__module__}.{AnalyzeLocalRuntimeMarker.__name__}"

    result = PythonModuleAnalyzerLocal().analyze_local_runtime(full_name, "add")

    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
    assert result == b"ok"
    assert os.path.isfile(os.path.join(captured["source_path"], "pyproject.toml"))
    assert os.path.normcase(captured["source_path"]) == os.path.normcase(project_root)
    assert captured["type_filter"] == full_name
    assert captured["method_filter"] == "add"


def test_analyze_local_runtime_analyzes_type_already_loaded():
    car_path = os.path.abspath(
        os.path.join(
            os.path.dirname(__file__),
            "..",
            "..",
            "..",
            "..",
            "test_resources",
            "local_directory_module",
            "car.py",
        )
    )
    module_name = "local_directory_module.car"
    spec = importlib.util.spec_from_file_location(module_name, car_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)

    full_name = f"{module_name}.Car"
    result = PythonModuleAnalyzerLocal().analyze_local_runtime(full_name)
    decoded = UnifiedGraftModelDeserializer(list(result), len(result)).deserialize()

    assert decoded.graft_model_type == UnifiedGraftModelType.LIBRARY
    type_names = []
    for payload_item in decoded.payload:
        if (
            isinstance(payload_item, UnifiedGraftModel)
            and payload_item.graft_model_type == UnifiedGraftModelType.TYPE_DEF
            and payload_item.payload
            and len(payload_item.payload) >= 2
        ):
            namespace_name = str(payload_item.payload[0] or "")
            class_name = str(payload_item.payload[1] or "")
            if namespace_name and class_name:
                type_names.append(f"{namespace_name}.{class_name}")

    assert full_name in type_names


def test_resolve_loaded_project_path_rejects_unknown_type():
    with pytest.raises(FileNotFoundError):
        PythonModuleAnalyzerLocal().resolve_loaded_project_path("does.not.exist.MissingType")
