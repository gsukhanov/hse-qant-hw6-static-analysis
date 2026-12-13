import base64
from io import BytesIO
from typing import Any

from javaobj import load


class OperationResponse:
    # Коды ответов сервера
    SUCCEED = 0
    ALREADY_LOGGED = 1
    NOT_LOGGED = 2
    NO_USER_INCORRECT_PASSWORD = 3
    INCORRECT_RESPONSE = 4
    UNDEFINED_ERROR = 5
    INCORRECT_SESSION = 6
    NO_MONEY = 7
    ENCODING_ERROR = 8
    ALREADY_INITIATED = 9
    NULL_ARGUMENT = 10
    CONNECTION_ERROR = 11

    # Предопределенные экземпляры. Аннотации объявляют атрибуты класса,
    # а значения присваиваются после определения класса (см. ниже).
    ACCOUNT_MANAGER_RESPONSE: "OperationResponse"
    NO_USER_INCORRECT_PASSWORD_RESPONSE: "OperationResponse"
    UNDEFINED_ERROR_RESPONSE: "OperationResponse"
    NOT_LOGGED_RESPONSE: "OperationResponse"
    INCORRECT_SESSION_RESPONSE: "OperationResponse"
    SUCCEED_RESPONSE: "OperationResponse"
    NO_MONEY_RESPONSE: "OperationResponse"
    ENCODING_ERROR_RESPONSE: "OperationResponse"
    ALREADY_INITIATED_RESPONSE: "OperationResponse"
    NULL_ARGUMENT_EXCEPTION: "OperationResponse"
    CONNECTION_ERROR_RESPONSE: "OperationResponse"

    def __init__(self, code: int, body: Any = None) -> None:
        self.code = code
        self.body = body

    @classmethod
    def from_string(cls, string: str) -> "OperationResponse":
        """Разбирает ответ сервера вида ``code`` или ``code|mode|payload``."""
        try:
            return cls._parse_result_string(string)
        except (ValueError, TypeError, RuntimeError):
            return cls(cls.UNDEFINED_ERROR, string)

    @classmethod
    def _parse_result_string(cls, string: str) -> "OperationResponse":
        code_text, separator, remainder = string.partition("|")
        code = int(code_text)
        if not separator:
            if code < 0:
                raise ValueError("Negative response code without body")
            return cls(code, None)

        mode_text, mode_separator, payload = remainder.partition("|")
        if not mode_separator:
            raise ValueError("Response mode is not followed by a payload")
        mode = int(mode_text)

        if mode == 1:
            return cls(code, payload)
        if mode == 2:
            return cls(code, cls._response_from_string(payload))
        if mode == 3:
            return cls(code, cls.from_string(payload))
        raise ValueError(f"Unknown response mode: {mode}")

    @classmethod
    def code_to_error_message(cls, code: int) -> str:
        messages = {
            cls.SUCCEED: "SUCCEED",
            cls.ALREADY_LOGGED: "ALREADY LOGGED OR REGISTERED",
            cls.NOT_LOGGED: "NOT LOGGED",
            cls.NO_USER_INCORRECT_PASSWORD: "INCORRECT PASSWORD OR NO SUCH USER",
            cls.INCORRECT_RESPONSE: "INCORRECT RESPONCE",
            cls.UNDEFINED_ERROR: "UNDEFINED ERROR",
            cls.INCORRECT_SESSION: "INCORRECT SESSION NUMBER",
            cls.NO_MONEY: "NOT ENOUGH MONEYS ON BALANCE",
            cls.ENCODING_ERROR: "ENCODING CANNOT BE MADE",
            cls.ALREADY_INITIATED: "ACCOUNT WAS ALREADY INITIATED",
            cls.NULL_ARGUMENT: "Null argument is prohibited",
            cls.CONNECTION_ERROR: "No connection to server",
        }
        return messages.get(code, f"CODE_{code}")

    def __str__(self) -> str:
        message = self.code_to_error_message(self.code)
        if self.body is not None:
            return f"{message}[{self.body}]"
        return message

    @staticmethod
    def _response_from_string(string: str) -> Any:
        try:
            data = base64.b64decode(string)
            java_obj = load(BytesIO(data))
            return java_obj.value
        except Exception as error:
            raise RuntimeError(f"Deserialization error: {error}") from error


# Инициализация статических экземпляров после определения класса
OperationResponse.ACCOUNT_MANAGER_RESPONSE = OperationResponse(
    OperationResponse.ALREADY_LOGGED, None
)
OperationResponse.NO_USER_INCORRECT_PASSWORD_RESPONSE = OperationResponse(
    OperationResponse.NO_USER_INCORRECT_PASSWORD, None
)
OperationResponse.UNDEFINED_ERROR_RESPONSE = OperationResponse(
    OperationResponse.UNDEFINED_ERROR, None
)
OperationResponse.NOT_LOGGED_RESPONSE = OperationResponse(
    OperationResponse.NOT_LOGGED, None
)
OperationResponse.INCORRECT_SESSION_RESPONSE = OperationResponse(
    OperationResponse.INCORRECT_SESSION, None
)
OperationResponse.SUCCEED_RESPONSE = OperationResponse(OperationResponse.SUCCEED, None)
OperationResponse.NO_MONEY_RESPONSE = OperationResponse(
    OperationResponse.NO_MONEY, None
)
OperationResponse.ENCODING_ERROR_RESPONSE = OperationResponse(
    OperationResponse.ENCODING_ERROR, None
)
OperationResponse.ALREADY_INITIATED_RESPONSE = OperationResponse(
    OperationResponse.ALREADY_INITIATED, None
)
OperationResponse.NULL_ARGUMENT_EXCEPTION = OperationResponse(
    OperationResponse.NULL_ARGUMENT, None
)
OperationResponse.CONNECTION_ERROR_RESPONSE = OperationResponse(
    OperationResponse.CONNECTION_ERROR, None
)
