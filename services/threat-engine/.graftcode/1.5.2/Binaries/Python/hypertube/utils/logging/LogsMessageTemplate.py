from enum import Enum

from hypertube.utils.logging.LogsRedactor import LogsRedactor


class LogsMessageTemplate(object):

    @staticmethod
    def render(template, args, properties):
        if not args or not template:
            return template

        builder = []
        arg_index = 0
        length = len(template)
        i = 0

        while i < length:
            character = template[i]

            if character in "{}" and i + 1 < length and template[i + 1] == character:
                builder.append(character)
                i += 2
                continue

            if character != "{":
                builder.append(character)
                i += 1
                continue

            closing_index = template.find("}", i + 1)
            if closing_index < 0 or arg_index >= len(args):
                builder.append(character)
                i += 1
                continue

            name_start, name_length = LogsMessageTemplate._read_placeholder_name(template, i + 1, closing_index)
            has_name = name_length > 0
            value = LogsMessageTemplate._format(args[arg_index])
            arg_index += 1
            if has_name and value and LogsRedactor.is_sensitive_key(template, name_start, name_length):
                value = LogsRedactor.PLACEHOLDER
            else:
                value = LogsRedactor.redact_value(value) or ""
            builder.append(value)

            if properties is not None and has_name:
                properties[template[name_start:name_start + name_length]] = value

            i = closing_index + 1

        if properties is not None:
            while arg_index < len(args):
                properties["arg" + str(arg_index)] = LogsRedactor.redact_value(
                    LogsMessageTemplate._format(args[arg_index])) or ""
                arg_index += 1

        return "".join(builder)

    @staticmethod
    def _format(value):
        if value is None:
            return None

        try:
            if isinstance(value, Enum):
                return value.name
            return str(value)
        except Exception:
            value_type = type(value)
            return "{0}.{1}".format(value_type.__module__, value_type.__qualname__)

    @staticmethod
    def _read_placeholder_name(template, start, end):
        name_end = end
        for scan in range(start, end):
            if template[scan] in ",:":
                name_end = scan
                break

        while start < name_end and template[start].isspace():
            start += 1

        while name_end > start and template[name_end - 1].isspace():
            name_end -= 1

        return start, name_end - start
