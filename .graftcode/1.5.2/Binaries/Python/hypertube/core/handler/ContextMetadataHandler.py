import threading

from hypertube.core.handler.ArrayHandler import ArrayHandler
from hypertube.utils.Command import Command
from hypertube.utils.CommandType import CommandType
from hypertube.utils.RuntimeName import RuntimeName
from hypertube.core.handler.AbstractHandler import AbstractHandler
from hypertube.core.handler.GetTypeHandler import (
    GetTypeHandler,
    _is_absent_request_context_module_name,
    _is_missing_graftcode_module_line,
)
from hypertube.core.handler.RequestContextScope import RequestContextScope


_REQUEST_CONTEXT_TYPE_NAME = "graftcode.context.request_context.RequestContext"
_resolution = None
_resolution_lock = threading.Lock()


class ContextMetadataHandler(AbstractHandler):

    def __init__(self):
        self._required_parameters_count = 1
        self._get_type_handler = GetTypeHandler()
        self._array_handler = ArrayHandler()

    def process(self, command):
        """Validates the command and applies the caller's headers only for the duration of this method (nothing is
        left behind). Handler.handle_command uses enter() instead, so the headers stay for the call."""
        scope = self.enter(command)
        if scope is not None:
            scope.restore()
        return 0

    def enter(self, command):
        """Gives the current call its own headers: sets exactly the caller's headers on RequestContext.current()
        (nothing left over from an earlier call on this thread). Call restore() on the returned scope when the
        call ends to put back the headers that were there before.
        Returns None when RequestContext is not available; the library is optional, so headers are
        ignored and the call proceeds. When RequestContext is available, a missing _set_headers
        or a set/restore failure still raises."""
        self.validate(command, self._required_parameters_count, self.__class__.__name__)

        headers = self._read_headers(command)

        resolution = self._resolve_context_type()
        if resolution["absent"]:
            return None

        context = resolution["current_method"]()
        if context is None:
            raise Exception("RequestContext.current() returned None.")

        previous_headers = dict(context.get_headers())
        resolution["set_headers_method"](context, headers)
        return RequestContextScope(lambda: resolution["set_headers_method"](context, previous_headers))

    def _read_headers(self, command):
        if not command.payload:
            raise Exception("Context metadata payload must contain an array command.")

        array_command = command.payload[0]
        if not isinstance(array_command, Command) or array_command.command_type is not CommandType.Array:
            raise Exception("Context metadata payload must be an array")

        values = self._array_handler.process(array_command)
        if len(values) % 2 != 0:
            raise Exception("Context metadata payload must contain key/value pairs.")

        headers = dict()
        for i in range(0, len(values), 2):
            key = values[i]
            if key is None or str(key).strip() == "":
                raise Exception("Context metadata key cannot be null or empty.")
            value = values[i + 1]
            if value is None:
                continue
            headers[key] = value
        return headers

    def _resolve_context_type(self):
        global _resolution
        if _resolution is not None:
            return _resolution
        with _resolution_lock:
            if _resolution is not None:
                return _resolution

            context_type = self._get_type_handler.try_get_type(_REQUEST_CONTEXT_TYPE_NAME)
            if context_type is None:
                _resolution = {"absent": True}
                return _resolution

            try:
                get_type_command = Command(RuntimeName.python, CommandType.GetType, _REQUEST_CONTEXT_TYPE_NAME)
                context_type = self._get_type_handler.process(get_type_command)
            except Exception as error:
                if self._is_request_context_absent(error):
                    _resolution = {"absent": True}
                    return _resolution
                raise

            current_method = getattr(context_type, "current", None)
            if not callable(current_method):
                raise Exception("RequestContext.current not found.")

            set_headers_method = getattr(context_type, "_set_headers", None)
            if not callable(set_headers_method):
                raise Exception("RequestContext._set_headers not found.")

            _resolution = {
                "absent": False,
                "current_method": current_method,
                "set_headers_method": set_headers_method,
            }
            return _resolution

    def _is_request_context_absent(self, error):
        if isinstance(error, ModuleNotFoundError):
            missing_name = getattr(error, "name", None)
            if missing_name:
                return _is_absent_request_context_module_name(missing_name)
            first_line = str(error).splitlines()[0] if str(error) else ""
            return _is_missing_graftcode_module_line(first_line)
        if isinstance(error, ImportError):
            first_line = str(error).splitlines()[0] if str(error) else ""
            return first_line in (
                "Module graftcode not found",
                "Module graftcode.context not found",
                "Module graftcode.context.request_context not found",
            )
        first_line = str(error).splitlines()[0] if str(error) else ""
        return first_line == "Type graftcode.context.request_context.RequestContext not found"
