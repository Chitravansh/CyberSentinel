"""Shared names for Python source trees, wheels, and analyze_local workdir copies."""

INIT_PY_FILE = "__init__.py"
WHEEL_FILE_SUFFIX = ".whl"
DIST_INFO_DIR_SUFFIX = ".dist-info"

EXCLUDED_DIRS = frozenset(
    {
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".tox",
        ".git",
        ".venv",
        "venv",
        "node_modules",
        "generated_output",
        "test_wheels",
        "test_resources",
        "test",
        "tests",
    }
)

ANALYZE_LOCAL_PROJECT_CONFIG_FILES = frozenset(
    {"pyproject.toml", "setup.cfg", "setup.py"}
)
