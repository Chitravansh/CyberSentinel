"""Regenerate shared METHOD_COMPLETION UGM CSV for Python runtime."""

from __future__ import annotations

import logging
from pathlib import Path

logging.disable(logging.CRITICAL)

from moduleanalyzer.src.core.handler.module_analyzer_local import PythonModuleAnalyzerLocal

FIXTURE_DIR = Path(__file__).resolve().parents[1] / "test_fixtures" / "method_completion_test"
CSV_OUTPUT = (
    Path(__file__).resolve().parents[5]
    / "graftcode-code-generator"
    / "resources"
    / "tests"
    / "by-source"
    / "python"
    / "method_completion_bytes.csv"
)


def main() -> None:
    analyzed_bytes = PythonModuleAnalyzerLocal().analyze_local(str(FIXTURE_DIR))
    CSV_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    CSV_OUTPUT.write_text(
        "\n".join(str(byte) for byte in analyzed_bytes),
        encoding="utf-8",
    )
    print(f"Regenerated {CSV_OUTPUT} ({len(analyzed_bytes)} bytes)")


if __name__ == "__main__":
    main()
