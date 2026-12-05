import os

from hypertube.utils.logging.LogsLevel import LogsLevel


def _parse_level(raw):
    if raw is None or not str(raw).strip():
        return None

    value = str(raw).strip().lower()
    for level in LogsLevel:
        if level.name.lower() == value:
            return level

    return None


def _read_minimum_level():
    parsed = _parse_level(os.environ.get("HYPERTUBE_LOG_LEVEL"))
    if parsed is not None:
        return parsed

    return LogsLevel.Debug if (os.environ.get("HYPERTUBE_DEBUG") or "").lower() == "true" else LogsLevel.Warning


def _read_queue_capacity():
    raw = os.environ.get("HYPERTUBE_LOG_QUEUE_CAPACITY")
    if raw is not None:
        try:
            parsed = int(raw.strip())
            if parsed >= HypertubeLogSettings.MINIMUM_QUEUE_CAPACITY:
                return parsed
        except ValueError:
            pass

    return 16384


def _read_flag(name, default_value):
    value = os.environ.get(name)
    if value is None or not value.strip():
        return default_value

    return value.lower() not in ("false", "0")


class HypertubeLogSettings(object):
    MINIMUM_QUEUE_CAPACITY = 256

    MINIMUM_LEVEL = _read_minimum_level()

    IS_ASYNC = _read_flag("HYPERTUBE_LOG_ASYNC", True)

    QUEUE_CAPACITY = _read_queue_capacity()

    @staticmethod
    def parse_level(raw):
        return _parse_level(raw)
