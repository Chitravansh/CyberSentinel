from hypertube.utils.logging.LogLineFormatter import LogLineFormatter
from hypertube.utils.logging.LogsMessageTemplate import LogsMessageTemplate


class LogEntry(object):
    __slots__ = ("_level", "_template", "_args", "_exception", "_rendered")

    def __init__(self, level, template, args, exception, rendered):
        self._level = level
        self._template = template
        self._args = args
        self._exception = exception
        self._rendered = rendered

    def append_to(self, builder):
        message = self._rendered
        if message is None:
            template = self._template
            if template is None:
                template = str(self._exception) if self._exception is not None else ""
            message = LogsMessageTemplate.render(template, self._args, None)

        LogLineFormatter.append(builder, self._level, message, self._exception)
