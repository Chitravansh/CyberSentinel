from hypertube.utils.Command import Command
from hypertube.utils.CommandType import CommandType


class LogsCommandResolver(object):

    @staticmethod
    def resolve_for_invoke(command):
        if command.command_type == CommandType.PassByValue:
            payload = command.payload
            if payload and isinstance(payload[0], Command):
                return payload[0]

        return command

    @staticmethod
    def resolve_for_handle(command, headers=None):
        reported = command

        while (len(reported.payload) > 1
               and isinstance(reported.payload[1], Command)
               and reported.command_type in (CommandType.PluginWrapper, CommandType.ContextMetadata)):
            if headers is not None and reported.command_type == CommandType.ContextMetadata:
                LogsCommandResolver._read_headers(reported, headers)

            reported = reported.payload[1]

        return LogsCommandResolver.resolve_for_invoke(reported)

    @staticmethod
    def _read_headers(metadata, headers):
        pairs = metadata.payload[0] if metadata.payload else None
        if not isinstance(pairs, Command):
            return

        payload = pairs.payload
        for i in range(0, len(payload) - 1, 2):
            key = payload[i]
            value = payload[i + 1]
            if isinstance(key, str) and isinstance(value, str):
                headers[key] = value
