"""Tests for ModuleAnalyzerService graft facade."""

import inspect

from moduleanalyzer.src.facade.module_analyzer_service import ModuleAnalyzerService


def test_public_surface_exposes_static_facade_methods() -> None:
    names = {
        name
        for name, member in inspect.getmembers(ModuleAnalyzerService)
        if inspect.isfunction(member) or inspect.ismethod(member)
    }
    assert "analyze" in names
    assert "analyze_local" in names
    assert "get_dependency_tree_local" in names
    assert "get_hosted_library_statistics_local" in names
