from typing import Optional

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse

# Ответы, которые клиент возвращает без изменений (тело не требуется).
_STATIC_RESPONSES: dict[int, OperationResponse] = {
    OperationResponse.CONNECTION_ERROR: OperationResponse.CONNECTION_ERROR_RESPONSE,
    OperationResponse.NOT_LOGGED: OperationResponse.NOT_LOGGED_RESPONSE,
    OperationResponse.INCORRECT_SESSION: OperationResponse.INCORRECT_SESSION_RESPONSE,
}


class Account:
    def __init__(self, login: str) -> None:
        self.storage: Optional[IAccountDataSource] = None
        self.login = login
        self.active_session: Optional[int] = None

    def get_login(self) -> str:
        return self.login

    def get_active_session(self) -> Optional[int]:
        return self.active_session

    def withdraw(self, amount: float) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE

        response = self.storage.withdraw(self.login, self.active_session, amount)
        return self._translate(response)

    def deposit(self, amount: float) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE

        response = self.storage.deposit(self.login, self.active_session, amount)
        return self._translate(response)

    def get_balance(self) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE

        response = self.storage.get_balance(self.login, self.active_session)
        return self._translate(response)

    def init_data_storage(self, accounts_data: IAccountDataSource) -> None:
        self.storage = accounts_data

    @staticmethod
    def _with_balance(code: int, response: OperationResponse) -> OperationResponse:
        if isinstance(response.body, float):
            return OperationResponse(code, response.body)
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    @classmethod
    def _translate(cls, response: OperationResponse) -> OperationResponse:
        """Приводит ответ сервера к ответу, ожидаемому клиентом."""
        if response.code in (
            OperationResponse.SUCCEED,
            OperationResponse.NO_MONEY,
        ):
            return cls._with_balance(response.code, response)
        if response.code == OperationResponse.UNDEFINED_ERROR:
            return response
        static_response = _STATIC_RESPONSES.get(response.code)
        if static_response is not None:
            return static_response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)
