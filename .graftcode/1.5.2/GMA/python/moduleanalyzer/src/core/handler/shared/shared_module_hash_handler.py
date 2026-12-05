import inspect
from typing import Any

from graftcode_protocol.models.unified_graft_model import UnifiedGraftModel

from moduleanalyzer.src.core.utils.module_name_hash import module_name_hash


class SharedModuleHashHandler:
    """
    Handler responsible for generating a unified graft model by returning the
    hash code of the module name where the analyzed object is defined.
    """

    def generate_unified_graft_model(
        self,
        analyzed_object: Any,
        _parent_command: UnifiedGraftModel,
        _handlers: Any,
    ) -> str:
        """
        Generates a unified graft model by determining the module in which the
        analyzed object is defined and returning the hash code of the module's
        name.

        :param analyzed_object: The object being analyzed, whose module name
                                hash is to be determined.
        :param _parent_command: The parent command related to the object
                                (unused, required by interface).
        :param _handlers: A collection of handlers (unused, required by interface).
        :return: Deterministic crc32 hash of the module name as a string, or
                 ``null`` if the module cannot be determined.
        """
        module = inspect.getmodule(analyzed_object)

        if module is None or module.__name__ is None:
            return "null"

        return module_name_hash(module.__name__)