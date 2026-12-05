_UNSET = object()


class LogsRedactor(object):
    PLACEHOLDER = "[REDACTED]"

    _SENSITIVE_KEY_MARKERS = (
        "authorization",
        "auth-token",
        "authtoken",
        "access-token",
        "accesstoken",
        "id-token",
        "idtoken",
        "refresh-token",
        "refreshtoken",
        "bearer",
        "jwt",
        "password",
        "passwd",
        "pwd",
        "secret",
        "apikey",
        "api-key",
        "api_key",
        "accesskey",
        "access-key",
        "sharedaccesskey",
        "sharedaccesskeyname",
        "connectionstring",
        "connection-string",
        "connstring",
        "connstr",
        "credential",
        "cookie",
        "x-api-key",
        "sas-token",
        "sastoken",
        "signature",
        "privatekey",
        "private-key",
        "client-secret",
        "clientsecret",
    )

    _SENSITIVE_VALUE_MARKERS = (
        "sharedaccesskey=",
        "accountkey=",
        "password=",
        "pwd=",
        "accesskey=",
        "endpoint=sb://",
        "accountendpoint=",
        "usersecretsid",
        "x-amz-",
        "aws_secret",
    )

    _BEARER_PREFIX = "Bearer "

    @staticmethod
    def redact_target(target):
        if not target:
            return target

        value = str(target)
        scheme_index = value.find("://")
        search_start = scheme_index + 3 if scheme_index >= 0 else 0
        at_index = value.find("@", search_start)
        if at_index <= search_start:
            return value

        if scheme_index >= 0:
            return value[:scheme_index + 3] + value[at_index + 1:]
        return value[at_index + 1:]

    @staticmethod
    def is_sensitive_key(key, start=0, length=None):
        if not key:
            return False

        if length is None:
            length = len(key) - start

        section = key[start:start + length].lower()
        for marker in LogsRedactor._SENSITIVE_KEY_MARKERS:
            if len(marker) <= length and marker in section:
                return True

        return False

    @staticmethod
    def redact_value(key_or_value, value=_UNSET):
        if value is _UNSET:
            return LogsRedactor._redact_plain_value(key_or_value)

        if LogsRedactor.is_sensitive_key(key_or_value):
            return value if not value else LogsRedactor.PLACEHOLDER

        return LogsRedactor._redact_plain_value(value)

    @staticmethod
    def redact_body(body):
        if not body:
            return body

        parts = None
        index = 0
        copied_up_to = 0

        while index < len(body):
            token_length = LogsRedactor._measure_sensitive_token(body, index)
            if token_length <= 0:
                index += 1
                continue

            if parts is None:
                parts = []
            parts.append(body[copied_up_to:index])
            parts.append(LogsRedactor.PLACEHOLDER)

            index += token_length
            copied_up_to = index

        if parts is None:
            return body

        parts.append(body[copied_up_to:])
        return "".join(parts)

    @staticmethod
    def _redact_plain_value(value):
        if not value:
            return value

        text = str(value)
        lowered = text.lower()
        if (any(marker in lowered for marker in LogsRedactor._SENSITIVE_VALUE_MARKERS)
                or LogsRedactor._looks_like_jwt(text)
                or LogsRedactor._looks_like_bearer(text)):
            return LogsRedactor.PLACEHOLDER

        return text

    @staticmethod
    def _measure_sensitive_token(value, start):
        if start > 0 and not LogsRedactor._is_token_boundary(value[start - 1]):
            return 0

        bearer_length = LogsRedactor._measure_bearer_token(value, start)
        if bearer_length > 0:
            return bearer_length

        return LogsRedactor._measure_jwt(value, start)

    @staticmethod
    def _measure_bearer_token(value, start):
        prefix = LogsRedactor._BEARER_PREFIX
        if (start + len(prefix) >= len(value)
                or value[start:start + len(prefix)].lower() != prefix.lower()):
            return 0

        end = start + len(prefix)
        while end < len(value) and not LogsRedactor._is_token_boundary(value[end]):
            end += 1

        return end - start if end - start > len(prefix) + 8 else 0

    @staticmethod
    def _measure_jwt(value, start):
        if start + 3 > len(value) or value[start:start + 3] != "eyJ":
            return 0

        end = start
        dot_count = 0
        while end < len(value) and not LogsRedactor._is_token_boundary(value[end]):
            if value[end] == ".":
                dot_count += 1
            end += 1

        return end - start if dot_count == 2 and end - start > 20 else 0

    @staticmethod
    def _is_token_boundary(character):
        return not character.isalnum() and character not in ".-_"

    @staticmethod
    def _looks_like_jwt(value):
        return value.startswith("eyJ") and value.count(".") == 2 and len(value) > 20

    @staticmethod
    def _looks_like_bearer(value):
        prefix = LogsRedactor._BEARER_PREFIX
        return value[:len(prefix)].lower() == prefix.lower() and len(value) > len(prefix) + 8
