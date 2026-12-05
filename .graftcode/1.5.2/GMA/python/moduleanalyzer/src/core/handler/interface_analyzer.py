import ast
import importlib
import importlib.util
import inspect
import os
import sys
from typing import List, Optional, Tuple, Type
import zipfile

from moduleanalyzer.src.core.python_source_layout import (
    ANALYZE_LOCAL_PROJECT_CONFIG_FILES,
    DIST_INFO_DIR_SUFFIX,
    EXCLUDED_DIRS,
    INIT_PY_FILE,
)
from moduleanalyzer.src.core.utils.type_filter_helper import TypeFilterHelper


class InterfaceAnalyzer:
    @staticmethod
    def return_classes_from_py(path: str, type_filter: str = "") -> List[Type]:
        """
        Returns a list of classes found in Python files. If a directory is provided,
        it will search recursively for Python files and return the classes found in those files.

        :param path: Path to a Python file or directory.
        :param type_filter: When non-empty, only import modules that declare at least one
            top-level class matching the GMA wildcard filter (AST pre-check).
        :return: List of classes found in the specified Python files.
        :raises FileNotFoundError: If the file or directory does not exist.
        :raises NotADirectoryError: If a directory is provided but a file was expected.
        """
        if not os.path.exists(path):
            raise FileNotFoundError(f"File or directory does not exist: {path}")

        if os.path.isfile(path):
            extracted_path = InterfaceAnalyzer._handle_archive_file(path)
            if extracted_path is None:  # Single Python file - use original path
                if not InterfaceAnalyzer._should_import_file_for_type_filter(
                    path, type_filter, analysis_root=None
                ):
                    return []
                return InterfaceAnalyzer._return_classes_from_file(path, analysis_root=None)
            path = extracted_path  # Use extracted directory path

        if os.path.isdir(path):
            return InterfaceAnalyzer._process_directory(path, type_filter, analysis_root=path)

        raise NotADirectoryError(f"Expected a file or directory but found: {path}")

    @staticmethod
    def _handle_archive_file(path: str) -> str | None:
        """
        Handles zip and whl file extraction.

        :param path: Path to the archive file.
        :return: Extracted directory path, or None if it's a regular Python file.
        """
        if path.endswith(".zip"):
            extract_dir = path[:-4]  # Remove the .zip extension
            with zipfile.ZipFile(path, "r") as zip_ref:
                zip_ref.extractall(extract_dir)
            # Scan extracted dir for .whl files and extract them
            InterfaceAnalyzer._extract_wheel_files(extract_dir)
            return extract_dir
        elif path.endswith(".whl"):
            extract_dir = path[:-4]  # Remove the .whl extension
            with zipfile.ZipFile(path, "r") as zip_ref:
                zip_ref.extractall(extract_dir)
            return extract_dir
        else:
            # Regular Python file - return None to indicate it should be processed directly
            return None

    @staticmethod
    def _should_import_file_for_type_filter(
        file_path: str, type_filter: str, analysis_root: Optional[str] = None
    ) -> bool:
        if not type_filter or not type_filter.strip():
            return True
        module_name, _, _ = InterfaceAnalyzer._get_package_context(
            file_path, analysis_root=analysis_root
        )
        try:
            with open(file_path, encoding="utf-8") as source_file:
                module_ast = ast.parse(source_file.read(), filename=file_path)
        except (OSError, SyntaxError):
            return False
        for node in module_ast.body:
            if not isinstance(node, ast.ClassDef):
                continue
            candidate = f"{module_name}.{node.name}"
            if TypeFilterHelper.matches_filter(candidate, type_filter):
                return True
        return False

    @staticmethod
    def _process_directory(
        path: str, type_filter: str = "", analysis_root: Optional[str] = None
    ) -> List[Type]:
        """
        Process all Python files in a directory recursively.
        Skips directories that appear to be extracted dependency wheels
        (sibling directories with .dist-info folders).

        :param path: Directory path to process.
        :param type_filter: Optional GMA type filter (AST pre-check before import).
        :return: List of classes found in all Python files.
        """
        classes = []

        for root, dirs, files in os.walk(path):
            # Skip .dist-info directories and known non-source directories
            dirs[:] = [
                d
                for d in dirs
                if not d.endswith(DIST_INFO_DIR_SUFFIX) and d not in EXCLUDED_DIRS
            ]

            # Skip sibling wheel directories (directories at parent level that are
            # extracted dependency wheels - they have their own .dist-info)
            if root != path:
                # Check if this is a sibling extracted wheel directory
                parent_of_root = os.path.dirname(root)
                if parent_of_root == os.path.dirname(path):
                    # This is a sibling directory - check if it's an extracted wheel
                    has_dist_info = any(
                        d.endswith(DIST_INFO_DIR_SUFFIX)
                        for d in os.listdir(root)
                        if os.path.isdir(os.path.join(root, d))
                    )
                    if has_dist_info:
                        continue

            for file in files:
                if file.endswith(".py"):
                    file_path = os.path.join(root, file)
                    if not InterfaceAnalyzer._should_import_file_for_type_filter(
                        file_path, type_filter, analysis_root=analysis_root
                    ):
                        continue
                    classes.extend(
                        InterfaceAnalyzer._return_classes_from_file(
                            file_path, analysis_root=analysis_root
                        )
                    )

        return InterfaceAnalyzer._filter_unique_types(classes)

    @staticmethod
    def _filter_unique_types(classes: List[Type]) -> List[Type]:
        """
        Remove duplicate class types from a list based on module and class name.

        Args:
            classes (List[Type]): List of class types to filter.

        Returns:
            List[Type]: List containing only unique class types, preserving the last occurrence.
        """
        unique_classes = {(cls.__module__, cls.__name__): cls for cls in classes}
        return list(unique_classes.values())

    @staticmethod
    def _extract_wheel_files(directory: str) -> None:
        """
        Recursively scans a directory for .whl files and extracts them.

        :param directory: Directory to scan for .whl files.
        """
        for root, _, files in os.walk(directory):
            for file in files:
                if file.endswith(".whl"):
                    whl_path = os.path.join(root, file)
                    InterfaceAnalyzer._extract_single_wheel(whl_path)

    @staticmethod
    def _extract_single_wheel(whl_path: str) -> None:
        """
        Extracts a single wheel file and creates necessary __init__.py files.

        :param whl_path: Path to the .whl file to extract.
        """
        extract_dir = whl_path[:-4]  # Remove the .whl extension
        with zipfile.ZipFile(whl_path, "r") as zip_ref:
            zip_ref.extractall(extract_dir)

        InterfaceAnalyzer._create_init_files(extract_dir)

    @staticmethod
    def _only_top_level_py_modules(dir_path: str) -> bool:
        """Flat ``*.py`` modules in ``dir_path`` (no packages, no relative imports)."""
        if not os.path.isdir(dir_path):
            return False
        py_paths: List[str] = []
        for name in os.listdir(dir_path):
            if name in EXCLUDED_DIRS or name.endswith(DIST_INFO_DIR_SUFFIX):
                continue
            path = os.path.join(dir_path, name)
            if os.path.isfile(path) and name.endswith(".py"):
                py_paths.append(path)
                continue
            if os.path.isdir(path):
                if os.path.isfile(os.path.join(path, INIT_PY_FILE)):
                    return False
                for _, subdirs, files in os.walk(path):
                    subdirs[:] = [d for d in subdirs if d not in EXCLUDED_DIRS]
                    if any(f.endswith(".py") for f in files):
                        return False
        if not py_paths:
            return False
        for path in py_paths:
            try:
                with open(path, encoding="utf-8") as source_file:
                    module_ast = ast.parse(source_file.read(), filename=path)
            except (OSError, SyntaxError):
                continue
            for node in ast.walk(module_ast):
                if isinstance(node, ast.ImportFrom) and node.level > 0:
                    return False
        return True

    @staticmethod
    def _should_omit_analysis_root_init_as_package_segment(
        directory: str, analysis_root: Optional[str]
    ) -> bool:
        """App/project tree root may carry ``__init__.py`` without being a package prefix."""
        if not analysis_root:
            return False
        if os.path.normpath(directory) != os.path.normpath(analysis_root):
            return False
        if not os.path.isfile(os.path.join(analysis_root, INIT_PY_FILE)):
            return False
        if not any(
            os.path.isfile(os.path.join(analysis_root, name))
            for name in ANALYZE_LOCAL_PROJECT_CONFIG_FILES
        ):
            return False
        for name in os.listdir(analysis_root):
            if name in EXCLUDED_DIRS or name.endswith(DIST_INFO_DIR_SUFFIX):
                continue
            child = os.path.join(analysis_root, name)
            if os.path.isdir(child) and os.path.isfile(
                os.path.join(child, INIT_PY_FILE)
            ):
                return True
        return False

    @staticmethod
    def _skip_layout_init(directory: str, extract_dir: str) -> bool:
        """Project root or setuptools ``src`` under it, when a real package sits below."""
        if not os.path.isfile(os.path.join(extract_dir, "pyproject.toml")):
            return False
        layout_src = os.path.join(extract_dir, "src")

        if directory == layout_src and InterfaceAnalyzer._only_top_level_py_modules(
            layout_src
        ):
            return True
        if directory == extract_dir:
            if InterfaceAnalyzer._only_top_level_py_modules(extract_dir):
                return True
            if os.path.isdir(layout_src) and InterfaceAnalyzer._only_top_level_py_modules(
                layout_src
            ):
                for name in os.listdir(extract_dir):
                    if name in EXCLUDED_DIRS:
                        continue
                    if os.path.isfile(os.path.join(extract_dir, name)) and name.endswith(
                        ".py"
                    ):
                        return False
                return True

        if directory != extract_dir and directory != layout_src:
            return False
        search_roots = (
            (layout_src,) if directory == layout_src else (extract_dir, layout_src)
        )
        for root in search_roots:
            if not os.path.isdir(root):
                continue
            for name in os.listdir(root):
                if name in EXCLUDED_DIRS or name.endswith(DIST_INFO_DIR_SUFFIX):
                    continue
                child = os.path.join(root, name)
                if os.path.isdir(child) and os.path.isfile(
                    os.path.join(child, INIT_PY_FILE)
                ):
                    return True
        return False

    @staticmethod
    def _create_init_files(extract_dir: str) -> None:
        """
        Create __init__.py files in all directories within the extracted directory.

        :param extract_dir: Directory where __init__.py files should be created.
        """
        for root_dir, dirs, _ in os.walk(extract_dir):
            if not InterfaceAnalyzer._skip_layout_init(root_dir, extract_dir):
                InterfaceAnalyzer._create_init_file_if_missing(root_dir)

            for dir_name in dirs:
                subdir_path = os.path.join(root_dir, dir_name)
                if not InterfaceAnalyzer._skip_layout_init(subdir_path, extract_dir):
                    InterfaceAnalyzer._create_init_file_if_missing(subdir_path)

    @staticmethod
    def _create_init_file_if_missing(directory: str) -> None:
        """
        Create an __init__.py file in the specified directory if it doesn't exist.

        :param directory: Directory where the __init__.py file should be created.
        """
        init_path = os.path.join(directory, INIT_PY_FILE)
        if not os.path.exists(init_path):
            os.makedirs(directory, exist_ok=True)
            with open(init_path, "w", encoding="utf-8") as init_file:
                init_file.write("# Package initialization file\n")

    @staticmethod
    def _get_package_context(
        file_path: str,
        analysis_root: Optional[str] = None,
    ) -> Tuple[str, Optional[str], Optional[str]]:
        """
        Determines the proper package context for a Python file.

        Walks parent directories that contain ``__init__.py``. ``package_name``
        is the outermost of those directories (``segments[0]``).

        For ``.../module_paths_demo/models/code_generation_request.py``:
        - module_name = ``module_paths_demo.models.code_generation_request``
        - package_name = ``module_paths_demo``
        - package_path = ``.../module_paths_demo``

        :param file_path: Absolute path to the Python file
        :return: Tuple of (module_name, package_name, package_path)
        """
        file_name = os.path.basename(file_path)
        parent_dir = os.path.dirname(file_path)

        if not os.path.isfile(os.path.join(parent_dir, INIT_PY_FILE)):
            module_name = os.path.splitext(file_name)[0]
            return module_name, None, None

        if InterfaceAnalyzer._should_omit_analysis_root_init_as_package_segment(
            parent_dir, analysis_root
        ):
            module_name = os.path.splitext(file_name)[0]
            return module_name, None, None

        segments: List[str] = []
        package_path = parent_dir
        current_dir = parent_dir
        while os.path.isfile(os.path.join(current_dir, INIT_PY_FILE)):
            if InterfaceAnalyzer._should_omit_analysis_root_init_as_package_segment(
                current_dir, analysis_root
            ):
                break
            segments.insert(0, os.path.basename(current_dir))
            package_path = current_dir
            grandparent = os.path.dirname(current_dir)
            if not os.path.isfile(os.path.join(grandparent, INIT_PY_FILE)):
                break
            current_dir = grandparent

        if file_name == INIT_PY_FILE:
            module_name = ".".join(segments)
        else:
            base_name = os.path.splitext(file_name)[0]
            module_name = ".".join(segments + [base_name])

        package_name = segments[0] if segments else None
        return module_name, package_name, package_path

    @staticmethod
    def _resolve_module_package_for_import(module_name: str, file_path: str) -> str:
        if os.path.basename(file_path) == INIT_PY_FILE:
            return module_name
        parent, _, _leaf = module_name.rpartition(".")
        return parent if parent else module_name

    @staticmethod
    def _ensure_dotted_packages_registered(
        module_name: str,
        file_path: str,
        root_package_name: str,
        root_package_path: str,
    ) -> None:
        if not root_package_name or not root_package_path:
            return

        is_init = os.path.basename(file_path) == INIT_PY_FILE
        if is_init:
            package_parts = module_name.split(".")
        elif "." in module_name:
            package_parts = module_name.rsplit(".", 1)[0].split(".")
        else:
            return

        if not package_parts or package_parts[0] != root_package_name:
            return

        InterfaceAnalyzer._setup_package_in_sys_modules(
            root_package_name, root_package_path
        )

        current_path = root_package_path
        dotted = [package_parts[0]]
        for part in package_parts[1:]:
            current_path = os.path.join(current_path, part)
            dotted.append(part)
            full_name = ".".join(dotted)
            init_path = os.path.join(current_path, INIT_PY_FILE)
            if not os.path.isfile(init_path):
                continue
            existing = sys.modules.get(full_name)
            if existing is not None and getattr(existing, "__path__", None) == [
                current_path
            ]:
                continue
            spec = importlib.util.spec_from_file_location(
                full_name,
                init_path,
                submodule_search_locations=[current_path],
            )
            if spec is None or spec.loader is None:
                continue
            package_module = importlib.util.module_from_spec(spec)
            package_module.__path__ = [current_path]
            package_module.__package__ = full_name
            sys.modules[full_name] = package_module

    @staticmethod
    def _setup_package_in_sys_modules(package_name: str, package_path: str) -> None:
        """
        Sets up a package in sys.modules so that relative imports work.

        Re-registers the package if the cached entry points at a different
        directory. This is important when the analyser is invoked multiple
        times in the same process with different sources that happen to
        share a top-level name (commonly ``src``): the first analysis would
        otherwise poison ``sys.modules`` for every subsequent one, so its
        sibling files could not be located for relative imports.

        :param package_name: Name of the package (e.g., "sdn_test_simple_car")
        :param package_path: Path to the package directory
        """
        existing = sys.modules.get(package_name)
        if existing is not None and getattr(existing, "__path__", None) == [
            package_path
        ]:
            return

        # Create a module spec for the package
        init_path = os.path.join(package_path, INIT_PY_FILE)

        # Add the parent directory to sys.path for imports
        parent_of_package = os.path.dirname(package_path)
        if parent_of_package not in sys.path:
            sys.path.insert(0, parent_of_package)

        # Create and register the package module
        package_spec = importlib.util.spec_from_file_location(
            package_name,
            init_path,
            submodule_search_locations=[package_path],
        )
        if package_spec and package_spec.loader:
            package_module = importlib.util.module_from_spec(package_spec)
            package_module.__path__ = [package_path]
            package_module.__package__ = package_name
            sys.modules[package_name] = package_module

    @staticmethod
    def _return_classes_from_file(
        file_path: str, analysis_root: Optional[str] = None
    ) -> List[Type]:
        """
        Helper method to return classes from a single Python file.

        :param file_path: Path to the Python file.
        :return: List of classes found in the Python file.
        :raises FileNotFoundError: If the file does not exist.
        :raises NotADirectoryError: If a directory is provided instead of a file.
        """
        if not os.path.isfile(file_path):
            raise NotADirectoryError(
                f"Expected a file but found a directory: {file_path}"
            )

        # Get package context for proper relative import handling
        module_name, package_name, package_path = (
            InterfaceAnalyzer._get_package_context(
                file_path, analysis_root=analysis_root
            )
        )

        # Add the parent directories to sys.path temporarily
        original_sys_path = sys.path.copy()

        classes = []
        try:
            # If this file is part of a package, set up the package context first
            # This ensures relative imports work correctly from the start
            if package_name and package_path:
                InterfaceAnalyzer._ensure_dotted_packages_registered(
                    module_name, file_path, package_name, package_path
                )
                # Add parent of package to sys.path so the package itself is
                # importable, and the package directory itself so *bare
                # sibling imports* written by the user (e.g. ``from
                # price_calculator import X`` instead of the Python-3-strict
                # ``from .price_calculator import X``) still resolve. This
                # mirrors the standalone branch below and is required for
                # sibling-module dirs promoted to packages by
                # ``_create_init_files`` in ``analyze_local``.
                parent_of_package = os.path.dirname(package_path)
                if parent_of_package not in sys.path:
                    sys.path.insert(0, parent_of_package)
                if package_path not in sys.path:
                    sys.path.insert(0, package_path)

                package_dir = os.path.dirname(file_path)
                search_locations = [package_path]
                if package_dir not in search_locations:
                    search_locations.append(package_dir)
                spec = importlib.util.spec_from_file_location(
                    module_name,
                    file_path,
                    submodule_search_locations=search_locations,
                )
            else:
                # Standalone file (no __init__.py in parent directory). Ensure
                # the file's directory is on sys.path so sibling file-to-file
                # sibling imports can be resolved, e.g.
                #
                #     src/
                #       billing_service.py  -> from price_calculator import X
                #       price_calculator.py -> class X: ...
                #
                # Without this, Python cannot find the sibling module unless
                # it happens to already be in sys.modules, which is
                # order-dependent when os.walk traverses the directory.
                file_dir = os.path.dirname(file_path)
                if file_dir and file_dir not in sys.path:
                    sys.path.insert(0, file_dir)
                spec = importlib.util.spec_from_file_location(module_name, file_path)

            if spec is None or getattr(spec, "loader", None) is None:
                # Could not create a loader for this file; skip safely
                print(
                    f"Warning: Unable to create import spec/loader for {file_path}; skipping."
                )
                return classes

            module = importlib.util.module_from_spec(spec)
            if package_name:
                module.__package__ = InterfaceAnalyzer._resolve_module_package_for_import(
                    module_name, file_path
                )
            sys.modules[module_name] = module

            try:
                spec.loader.exec_module(module)
                for name, obj in inspect.getmembers(module):
                    if name.startswith("_"):
                        continue
                    if inspect.isclass(obj):
                        # Only include classes that are defined in this module,
                        # not imported from other modules (like dependencies)
                        if hasattr(obj, "__module__") and obj.__module__ == module_name:
                            classes.append(obj)
            except ImportError as ie:
                # Log import errors but continue processing other files
                print(f"ImportError when loading {file_path}: {str(ie)}")
            except Exception as e:
                # Catch other exceptions (e.g., pytest Skipped) to avoid crashing the analyzer
                e_type = type(e).__name__
                print(f"Error when loading {file_path}: {e_type}: {str(e)}")
        finally:
            # Restore the original sys.path
            sys.path = original_sys_path

        return classes

    @staticmethod
    def _resolve_directory_path(path: str) -> str:
        """
        Returns the directory based on the given filesystem path.
        - If the path points to a directory, returns it as-is.
        - If it points to a file, returns the directory containing that file.
        - Raises FileNotFoundError if the path does not exist.
        """
        try:
            abs_path = os.path.abspath(path)
        except Exception as e:
            raise ValueError(f"Failed to process path '{path}': {e}")

        if not os.path.exists(abs_path):
            raise FileNotFoundError(f"File or directory does not exist: {abs_path}")

        if os.path.isdir(abs_path):
            return abs_path
        elif os.path.isfile(abs_path):
            return os.path.dirname(abs_path)
        else:
            raise ValueError(f"Unsupported path type: {abs_path}")

    @staticmethod
    def _resolve_directory_name_or_file_name(path: str) -> str:
        """
        Resolve the name of a directory or a file (without extension) from a given path.

        - If the path points to a directory, returns the directory name.
        - If the path points to a file, returns the file name without its extension.
        - Raises a ValueError if the path does not refer to an existing file or directory.

        Args:
            path (str): Absolute or relative filesystem path.

        Returns:
            str: Directory name or file name without extension.

        Raises:
            ValueError: If the provided path is neither a valid file nor directory.
            OSError: If an unexpected filesystem error occurs during path resolution.
        """
        if os.path.isdir(path):
            return os.path.basename(os.path.normpath(path))
        elif os.path.isfile(path):
            return os.path.splitext(os.path.basename(path))[0]
        else:
            raise ValueError(f"Unsupported file/directory path type: {path}")
