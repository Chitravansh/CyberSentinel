import sys

from hypertube.utils.logging.AsyncLogSink import AsyncLogSink
from hypertube.utils.logging.HypertubeLogger import HypertubeLogger
from hypertube.utils.logging.HypertubeLogSettings import HypertubeLogSettings
from hypertube.utils.logging.IHypertubeLogger import IHypertubeLogger
from hypertube.utils.logging.LogEntry import LogEntry
from hypertube.utils.logging.LogLineFormatter import LogLineFormatter
from hypertube.utils.logging.LogsLevel import LogsLevel
from hypertube.utils.logging.LogsMessageTemplate import LogsMessageTemplate

_UNSET = object()


class BridgeHypertubeLogger(IHypertubeLogger):

    def is_enabled(self, level):
        return HypertubeLogger.is_enabled(level)

    def log(self, level, message_template=_UNSET, *args):
        if not isinstance(level, LogsLevel):
            if message_template is not _UNSET:
                args = (message_template,) + args
            message_template = level
            level = LogsLevel.Info
        elif message_template is _UNSET:
            message_template = None

        BridgeHypertubeLogger._write(level, message_template, args, None)

    def log_exception(self, exception, message_template=None, *args):
        BridgeHypertubeLogger._write(LogsLevel.Error, message_template, args, exception)

    @staticmethod
    def _write(level, message_template, args, exception):
        listeners = HypertubeLogger._listeners
        record_span_event = False
        for listener in listeners:
            if listener.is_requested():
                record_span_event = True
                break

        write_to_console = level >= HypertubeLogger.minimum_level

        if not record_span_event and not write_to_console:
            return

        rendered = None

        if record_span_event:
            properties = {}
            rendered = LogsMessageTemplate.render(
                BridgeHypertubeLogger._template_or_message(message_template, exception),
                args,
                properties)

            for listener in listeners:
                if listener.is_requested():
                    listener.on_log(level, rendered, properties, exception)

        if not write_to_console:
            return

        if HypertubeLogSettings.IS_ASYNC:
            AsyncLogSink.enqueue(LogEntry(level, message_template, args, exception, rendered))
            return

        if rendered is None:
            rendered = LogsMessageTemplate.render(
                BridgeHypertubeLogger._template_or_message(message_template, exception),
                args,
                None)

        sys.stdout.write(LogLineFormatter.format(level, rendered, exception) + "\n")

    @staticmethod
    def _template_or_message(message_template, exception):
        if message_template is not None:
            return message_template
        return str(exception) if exception is not None else ""


BridgeHypertubeLogger.INSTANCE = BridgeHypertubeLogger()
