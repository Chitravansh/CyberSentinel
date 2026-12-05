import threading

from hypertube.utils.abstractions.IHypertubeHandling import IHypertubeHandling
from hypertube.utils.abstractions.IHypertubeInvocation import IHypertubeInvocation


class HypertubeBroker:
    _listeners = ()
    _lock = threading.Lock()

    @staticmethod
    def attach(listener):
        if listener is None:
            raise ValueError("listener must not be None")

        with HypertubeBroker._lock:
            current = HypertubeBroker._listeners
            if any(existing is listener for existing in current):
                return
            HypertubeBroker._listeners = current + (listener,)

    @staticmethod
    def detach(listener=None):
        with HypertubeBroker._lock:
            if listener is None:
                HypertubeBroker._listeners = ()
                return

            HypertubeBroker._listeners = tuple(
                existing for existing in HypertubeBroker._listeners if existing is not listener)

    @staticmethod
    def on_execute(context, command, connection_data):
        for listener in HypertubeBroker._listeners:
            if isinstance(listener, IHypertubeInvocation):
                listener.on_execute(context, command, connection_data)

    @staticmethod
    def on_response(context, response):
        for listener in HypertubeBroker._listeners:
            if isinstance(listener, IHypertubeInvocation):
                listener.on_response(context, response)

    @staticmethod
    def on_invocation_error(context, exception):
        for listener in HypertubeBroker._listeners:
            if isinstance(listener, IHypertubeInvocation):
                listener.on_invocation_error(context, exception)

    @staticmethod
    def on_process(context, command):
        for listener in HypertubeBroker._listeners:
            if isinstance(listener, IHypertubeHandling):
                listener.on_process(context, command)

    @staticmethod
    def on_processed(context, response):
        for listener in HypertubeBroker._listeners:
            if isinstance(listener, IHypertubeHandling):
                listener.on_processed(context, response)

    @staticmethod
    def on_handling_error(context, exception):
        for listener in HypertubeBroker._listeners:
            if isinstance(listener, IHypertubeHandling):
                listener.on_handling_error(context, exception)
