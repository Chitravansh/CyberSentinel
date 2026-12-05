class LogLineFormatter(object):

    @staticmethod
    def append(builder, level, message, exception):
        line = ["[Graftcode:", level.name, "] operationId=- parentSpanId=-"]

        if message:
            line.append(" ")
            line.append(message)

        if exception is not None:
            line.append(" exception=")
            line.append(type(exception).__name__)
            line.append(": ")
            line.append(str(exception))

        builder.append("".join(line).rstrip())

    @staticmethod
    def format(level, message, exception):
        builder = []
        LogLineFormatter.append(builder, level, message, exception)
        return builder[0]
