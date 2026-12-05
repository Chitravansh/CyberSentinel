import ast
import os
import sys

from hypertube.core.handler.AbstractHandler import AbstractHandler
from hypertube.core.handler.LoadLibraryHandler import LoadLibraryHandler
from hypertube.core.namespaceCache.NamespaceCache import NamespaceCache
from hypertube.core.typeCache.TypeCache import TypeCache
from hypertube.core.valueTypesParser.ValueTypeParser import ValueTypeParser
from hypertube.utils.LazyModuleLoader import LazyModuleLoader


_ABSENT_REQUEST_CONTEXT_MODULE_NAMES = frozenset((
    "graftcode",
    "graftcode.context",
    "graftcode.context.request_context",
))


def _is_absent_request_context_module_name(name):
    return name in _ABSENT_REQUEST_CONTEXT_MODULE_NAMES


def _is_missing_graftcode_module_line(first_line):
    for name in _ABSENT_REQUEST_CONTEXT_MODULE_NAMES:
        if first_line == "No module named '%s'" % name or first_line == 'No module named "%s"' % name:
            return True
    return False


class GetTypeHandler(AbstractHandler):
    def __init__(self):
        self._required_parameters_count = 1
        self.namespace_cache = NamespaceCache()
        self.type_cache = TypeCache()

    def process(self, command):
        try:
            self.validate(command, self._required_parameters_count, self.__class__.__name__)

            payload = list(command.payload)
            # Foo[] and Foo[][] resolve to list; the innermost element type is the one checked below.
            is_array = payload[-1].endswith("[]")
            if is_array:
                payload[-1] = payload[-1].rstrip("[]")
            type_to_check = self._get_type_from_payload(payload)

            if type_to_check is None:
                raise Exception(f"Type {command.payload[0]} not found")

            caches_are_empty = (
                self.namespace_cache.is_namespace_cache_empty()
                and self.type_cache.is_type_cache_empty()
            )
            is_allowed = (
                ValueTypeParser.is_parsable_value_type(type_to_check)
                or caches_are_empty
                or self.namespace_cache.is_type_allowed(type_to_check)
                or self.type_cache.is_type_allowed(type_to_check)
            )
            if not is_allowed:
                allowed_namespaces = ", ".join(self.namespace_cache.get_cached_namespaces())
                allowed_types = ", ".join(self.type_cache.get_cached_types())
                raise Exception(
                    f"Type {command.payload[-1] if is_array else getattr(type_to_check, '__name__', command.payload[-1])} not allowed. \nAllowed namespaces: {allowed_namespaces}\nAllowed types: {allowed_types}")

            return list if is_array else type_to_check

        except Exception as e:
            exc_type = type(e)
            sys_path = "\n".join(sys.path)
            available_types = "\n".join(self.get_all_available_types())
            new_message = str(e) + "\nMake sure that your python solution is in one of this directories:\n" + sys_path  + "\n\nAvailable user types:\n" + available_types + "\n\n"
            if isinstance(e, ModuleNotFoundError):
                new_exc = ModuleNotFoundError(new_message, name=e.name, path=e.path)
            elif isinstance(e, ImportError):
                new_exc = ImportError(new_message, name=e.name, path=e.path)
            else:
                new_exc = exc_type(new_message)
            raise new_exc.with_traceback(e.__traceback__) from None

    def try_get_type(self, type_name):
        """Returns the type if it can be imported, or None if the module/type is not installed.
        Import failures from inside an installed package are raised, not treated as missing."""
        try:
            return self._get_type_from_payload(type_name.split("."))
        except ModuleNotFoundError as error:
            missing_name = getattr(error, "name", None)
            if _is_absent_request_context_module_name(missing_name):
                return None
            first_line = str(error).splitlines()[0] if str(error) else ""
            if _is_missing_graftcode_module_line(first_line):
                return None
            raise
        except ImportError as error:
            first_line = str(error).splitlines()[0] if str(error) else ""
            if first_line in (
                "Module graftcode not found",
                "Module graftcode.context not found",
                "Module graftcode.context.request_context not found",
            ):
                return None
            raise

    def _get_type_from_payload(self, payload):
        if len(payload) == 1:
            type_name = payload[0].split(".")
            if len(type_name) == 1:
                module = LazyModuleLoader.get_module(type_name[0])
                if module is None:
                    raise ImportError(f"Module {type_name[0]} not found")
                return module
            else:
                return self._get_type_from_nested_payload(type_name)
        else:
            return self._get_type_from_nested_payload(payload)

    def _get_type_from_nested_payload(self, payload):
        module_name = ".".join(payload[:-1])
        class_name = payload[-1]
        loaded_module = LazyModuleLoader.get_module(module_name)
        if loaded_module is None:
            raise ImportError(f"Module {module_name} not found")
        return getattr(loaded_module, class_name)

    def get_all_available_types(self):
        """Get all available types without loading/executing any modules."""
        available_types = set()
        for directory in LoadLibraryHandler.loaded_dir_and_files:
            for root, _, files in os.walk(directory):
                if "Binaries" in root:
                    continue
                for file in files:
                    if file.lower().endswith(".py") and file != "__init__.py":
                        file_path = os.path.join(root, file)
                        module_name = os.path.splitext(file)[0]
                        module_path = os.path.relpath(os.path.join(root, module_name), directory).replace(os.sep, ".")
                        
                        try:
                            # Extract class names using AST without executing code
                            class_names = self._extract_classes_from_file(file_path)
                            for class_name in class_names:
                                qualified_name = f"{module_path}.{class_name}"
                                available_types.add(qualified_name)
                        except Exception:
                            # Skip files that can't be parsed
                            pass
        return sorted(available_types)

    def _extract_classes_from_file(self, file_path):
        """Extract class names from a Python file using AST parsing (no code execution)."""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            # Parse the file into an Abstract Syntax Tree
            tree = ast.parse(content, filename=file_path)
            class_names = []
            
            # Walk through all nodes in the AST
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    # Only include public classes (not starting with underscore)
                    if not node.name.startswith('_'):
                        class_names.append(node.name)
            
            return class_names
            
        except (SyntaxError, UnicodeDecodeError, FileNotFoundError, OSError):
            # Return empty list if file can't be parsed or read
            return []