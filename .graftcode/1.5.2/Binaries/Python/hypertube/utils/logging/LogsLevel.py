from enum import IntEnum


class LogsLevel(IntEnum):
    Trace = 0
    Debug = 1
    Info = 2
    Warning = 3
    Error = 4
    Off = 2147483647

    def is_at_least(self, minimum):
        return bool(self >= minimum)

    def __str__(self):
        return self.name
