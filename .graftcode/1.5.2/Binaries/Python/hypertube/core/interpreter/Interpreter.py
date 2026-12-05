import os

from hypertube.core.handler.Handler import Handler
from hypertube.core.protocol.CommandDeserializer import CommandDeserializer
from hypertube.core.protocol.CommandSerializer import CommandSerializer
from hypertube.utils.Command import Command
from hypertube.utils.CommandType import CommandType
from hypertube.utils.RuntimeName import RuntimeName
from hypertube.utils.abstractions.HypertubeBroker import HypertubeBroker
from hypertube.utils.abstractions.HypertubeCallContext import HypertubeCallContext
from hypertube.utils.connectionData.IConnectionData import IConnectionData
from hypertube.utils.connectionData.Http2ConnectionData import Http2ConnectionData
from hypertube.utils.connectionData.WsConnectionData import WsConnectionData
from hypertube.utils.connectionData.InMemoryConnectionData import InMemoryConnectionData
from hypertube.utils.logging.HypertubeLogger import HypertubeLogger
from hypertube.utils.logging.LogsCommandResolver import LogsCommandResolver
from hypertube.utils.logging.LogsLevel import LogsLevel


class Interpreter:
    debug_mode = (os.environ.get("HYPERTUBE_DEBUG") or "").lower() == "true"

    @staticmethod
    def execute(command, connection_data: IConnectionData):
        logger = HypertubeLogger.get_logger()
        with HypertubeCallContext() as context:
            command_to_report = LogsCommandResolver.resolve_for_invoke(command)
            logged_command_type = command_to_report.command_type
            HypertubeBroker.on_execute(context, command, connection_data)
            try:
                logger.log(
                    LogsLevel.Info,
                    "Hypertube invoking {CommandType} on the {RuntimeName} runtime",
                    logged_command_type,
                    command_to_report.runtime_name)

                if Interpreter.debug_mode and logger.is_enabled(LogsLevel.Debug):
                    Interpreter._log_debug(logger, "Command sent from calling side: ", str(command))

                message_byte_array = CommandSerializer.serialize(command, connection_data)

                if isinstance(connection_data, WsConnectionData):
                    from hypertube.core.webSocketClient.WebSocketClient import WebSocketClient
                    response_byte_array = WebSocketClient.send_message(connection_data, message_byte_array)
                elif isinstance(connection_data, Http2ConnectionData):
                    from hypertube.core.http2Client.Http2Client import Http2Client
                    response_byte_array = Http2Client.send_message(connection_data, message_byte_array)
                else:
                    if len(connection_data.get_headers()) > 0:
                        context_metadata_payload = Interpreter.build_context_metadata_payload(command, connection_data)
                        command = Command(command.runtime_name, CommandType.ContextMetadata,
                                          [context_metadata_payload, command])
                        message_byte_array = CommandSerializer.serialize(command, connection_data)

                    if command.runtime_name == RuntimeName.python and isinstance(connection_data, InMemoryConnectionData):
                        from hypertube.core.receiver.Receiver import Receiver
                        response_byte_array = Receiver.send_command(message_byte_array)
                    else:
                        from hypertube.core.transmitter.Transmitter import Transmitter
                        response_byte_array = Transmitter.send_command(message_byte_array, connection_data.get_config())

                response = CommandDeserializer.deserialize(response_byte_array)

                if Interpreter.debug_mode and logger.is_enabled(LogsLevel.Debug):
                    Interpreter._log_debug(logger, "Command received on calling side: ", str(response))

                logger.log(
                    LogsLevel.Info,
                    "Hypertube completed {CommandType} on the {RuntimeName} runtime with a {ResponseType} response",
                    logged_command_type,
                    command_to_report.runtime_name,
                    response.command_type)

                HypertubeBroker.on_response(context, response)

                return response
            except Exception as ex:
                logger.log_exception(
                    ex,
                    "Hypertube failed invoking {CommandType} on the {RuntimeName} runtime",
                    logged_command_type,
                    command.runtime_name)
                HypertubeBroker.on_invocation_error(context, ex)
                raise

    @staticmethod
    def process(message_byte_array):
        command = CommandDeserializer.deserialize(message_byte_array)

        logger = HypertubeLogger.get_logger()
        with HypertubeCallContext() as context:
            command_to_report = LogsCommandResolver.resolve_for_handle(command)
            HypertubeBroker.on_process(context, command)
            if Interpreter.debug_mode and logger.is_enabled(LogsLevel.Debug):
                Interpreter._log_debug(logger, "Command received on called side", str(command))

            try:
                logger.log(
                    LogsLevel.Info,
                    "Hypertube handling {CommandType} on the {RuntimeName} runtime",
                    command_to_report.command_type,
                    command_to_report.runtime_name)

                response = Handler.handle_command(command)

                if Interpreter.debug_mode and logger.is_enabled(LogsLevel.Debug):
                    Interpreter._log_debug(logger, "Response sent from called side: ", str(response))

                logger.log(
                    LogsLevel.Info,
                    "Hypertube handled {CommandType} on the {RuntimeName} runtime",
                    command_to_report.command_type,
                    command_to_report.runtime_name)

                HypertubeBroker.on_processed(context, response)

                return response
            except Exception as ex:
                logger.log_exception(
                    ex,
                    "Hypertube failed handling {CommandType} on the {RuntimeName} runtime",
                    command_to_report.command_type,
                    command_to_report.runtime_name)
                HypertubeBroker.on_handling_error(context, ex)
                raise

    @staticmethod
    def _log_debug(logger, message: str, details: str):
        logger.log(
            LogsLevel.Debug,
            "{Message} {Details}",
            message,
            details)

    @staticmethod
    def build_context_metadata_payload(command, connection_data: IConnectionData):
        metadata_payload = []
        headers = connection_data.get_headers()

        for key, value in headers.items():
            metadata_payload.append(key)
            metadata_payload.append(value)

        return Command(command.runtime_name, CommandType.Array, metadata_payload)
