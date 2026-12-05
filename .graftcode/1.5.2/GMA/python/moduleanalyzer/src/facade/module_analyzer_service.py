from __future__ import annotations

from moduleanalyzer.src.core.handler.module_analyzer import PythonModuleAnalyzer
from moduleanalyzer.src.core.handler.module_analyzer_local import PythonModuleAnalyzerLocal


class ModuleAnalyzerService:
    """Graft / gg entry point for Python module analysis (blob and local workflows)."""

    @staticmethod
    def analyze(
        container_name: str,
        input_blob_name: str,
        trace_id: str = "",
        parent_trace_id: str = "",
    ) -> bytes:
        return PythonModuleAnalyzer().analyze(
            container_name,
            input_blob_name,
            trace_id,
            parent_trace_id,
        )

    @staticmethod
    def analyze_local(
        source_path: str,
        type_filter: str = "",
        method_filter: str = "",
    ) -> bytes:
        return PythonModuleAnalyzerLocal().analyze_local(
            source_path,
            type_filter,
            method_filter,
        )

    @staticmethod
    def analyze_local_runtime(
        type_names: str,
        method_filter: str = "",
    ) -> bytes:
        return PythonModuleAnalyzerLocal().analyze_local_runtime(
            type_names,
            method_filter,
        )

    @staticmethod
    def get_hosted_library_statistics_local(analyzed_package: bytes) -> str:
        return PythonModuleAnalyzerLocal().get_hosted_library_statistics_local(
            analyzed_package
        )

    @staticmethod
    def get_dependency_tree_local(source_path: str) -> str:
        return PythonModuleAnalyzerLocal().get_dependency_tree_local(source_path)
