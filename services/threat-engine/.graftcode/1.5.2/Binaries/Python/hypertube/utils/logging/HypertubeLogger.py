import threading

from hypertube.utils.logging.AsyncLogSink import AsyncLogSink
from hypertube.utils.logging.HypertubeLogSettings import HypertubeLogSettings


class HypertubeLogger(object):
    minimum_level = HypertubeLogSettings.MINIMUM_LEVEL

    _listeners = ()
    _listeners_lock = threading.Lock()
    _logger = None

    @staticmethod
    def get_logger():
        logger = HypertubeLogger._logger
        if logger is None:
            from hypertube.utils.logging.BridgeHypertubeLogger import BridgeHypertubeLogger
            logger = HypertubeLogger._logger = BridgeHypertubeLogger.INSTANCE
        return logger

    @staticmethod
    def attach(listener):
        if listener is None:
            raise ValueError("listener must not be None")

        with HypertubeLogger._listeners_lock:
            current = HypertubeLogger._listeners
            if any(existing is listener for existing in current):
                return
            HypertubeLogger._listeners = current + (listener,)

    @staticmethod
    def detach(listener=None):
        with HypertubeLogger._listeners_lock:
            if listener is None:
                HypertubeLogger._listeners = ()
                return

            HypertubeLogger._listeners = tuple(
                existing for existing in HypertubeLogger._listeners if existing is not listener)

    @staticmethod
    def is_enabled(level):
        if level >= HypertubeLogger.minimum_level:
            return True

        for listener in HypertubeLogger._listeners:
            if listener.is_requested():
                return True

        return False

    @staticmethod
    def flush(timeout=2.0):
        return not HypertubeLogSettings.IS_ASYNC or AsyncLogSink.flush(timeout)
