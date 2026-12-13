import threading
from collections import deque
from typing import Optional

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse

# Коды, которые пробрасываются клиенту как есть в соответствующей операции.
_REGISTER_ERRORS = frozenset(
    {
        OperationResponse.CONNECTION_ERROR,
        OperationResponse.UNDEFINED_ERROR,
        OperationResponse.ALREADY_INITIATED,
    }
)
_LOGIN_ERRORS = frozenset(
    {
        OperationResponse.CONNECTION_ERROR,
        OperationResponse.UNDEFINED_ERROR,
        OperationResponse.NO_USER_INCORRECT_PASSWORD,
        OperationResponse.ALREADY_LOGGED,
    }
)
_LOGOUT_ERRORS = frozenset(
    {
        OperationResponse.SUCCEED,
        OperationResponse.CONNECTION_ERROR,
        OperationResponse.UNDEFINED_ERROR,
        OperationResponse.NOT_LOGGED,
        OperationResponse.INCORRECT_SESSION,
    }
)


class AccountManager:
    def __init__(
        self,
        serv: IAuthorizationSource,
        server_accounts_data: IAccountDataSource,
    ) -> None:
        self.server_auth_data: Optional[IAuthorizationSource] = None
        self.server_accounts_data: Optional[IAccountDataSource] = None
        self.exceptions_list: deque[OperationException] = deque()
        self.accounts_lock = threading.Lock()
        self.exceptions_lock = threading.Lock()
        self.active_accounts: dict[str, Account] = {}
        self.init(serv, server_accounts_data)

    @staticmethod
    def get_encoded_password(password: str) -> Optional[str]:
        return f"encoded_{password}" if password else None

    def init(
        self,
        auth_source: IAuthorizationSource,
        data_source: IAccountDataSource,
    ) -> None:
        if self.server_auth_data is not None or self.server_accounts_data is not None:
            raise OperationException(
                OperationResponse(code=OperationResponse.ALREADY_INITIATED)
            )
        if not auth_source or not data_source:
            raise OperationException(
                OperationResponse(code=OperationResponse.NULL_ARGUMENT)
            )
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    def register(self, login: str, password: str) -> Optional[Account]:
        if not login or not password:
            self.register_exception(
                OperationException(
                    OperationResponse(code=OperationResponse.NULL_ARGUMENT)
                )
            )
            return None

        with self.accounts_lock:
            if login in self.active_accounts:
                self.register_exception(
                    OperationException(
                        OperationResponse(code=OperationResponse.ALREADY_INITIATED)
                    )
                )
                return None

            encoded_password = self.get_encoded_password(password) or password
            response = self.call_register(login, encoded_password)
            if response.code != OperationResponse.SUCCEED:
                self._record_error(response, _REGISTER_ERRORS)
                return None

            account = response.body
            if not isinstance(account, Account):
                self._record_error(
                    OperationResponse(OperationResponse.INCORRECT_RESPONSE, response),
                    _REGISTER_ERRORS,
                )
                return None
            self.active_accounts[login] = account
            return account

    def login(self, login: str, password: str) -> Optional[Account]:
        if not login or not password:
            self.register_exception(
                OperationException(
                    OperationResponse(code=OperationResponse.NULL_ARGUMENT)
                )
            )
            return None

        with self.accounts_lock:
            active_account = self.active_accounts.get(login)
            if active_account is not None:
                self.register_exception(
                    OperationException(
                        OperationResponse(
                            code=OperationResponse.ALREADY_LOGGED,
                            body=active_account.active_session,
                        )
                    )
                )
                return None

            encoded_password = self.get_encoded_password(password) or password
            response = self.call_login(login, encoded_password)
            if response.code != OperationResponse.SUCCEED:
                self._record_error(response, _LOGIN_ERRORS)
                return None

            account = response.body
            if not isinstance(account, Account):
                self._record_error(
                    OperationResponse(OperationResponse.INCORRECT_RESPONSE, response),
                    _LOGIN_ERRORS,
                )
                return None
            self.active_accounts[login] = account
            return account

    def call_register(self, login: str, password: str) -> OperationResponse:
        response = self._auth_source().register(login, password)
        if response.code == OperationResponse.SUCCEED:
            return self._account_from_session(login, response)
        if response.code in _REGISTER_ERRORS:
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def call_login(self, login: str, password: str) -> OperationResponse:
        response = self._auth_source().login(login, password)
        if response.code == OperationResponse.SUCCEED:
            return self._account_from_session(login, response)
        if response.code in _LOGIN_ERRORS:
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def call_logout(self, account: Account) -> OperationResponse:
        session = account.get_active_session()
        if session is None:
            return OperationResponse(code=OperationResponse.NOT_LOGGED)
        response = self._auth_source().logout(account.get_login(), session)
        if response.code in _LOGOUT_ERRORS:
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def logout(self, account: Optional[Account]) -> bool:
        if account is None or not account.get_login():
            self.register_exception(
                OperationException(
                    OperationResponse(code=OperationResponse.NULL_ARGUMENT)
                )
            )
            return False

        login = account.get_login()
        with self.accounts_lock:
            active_account = self.active_accounts.get(login)
        if active_account is None:
            self.register_exception(
                OperationException(OperationResponse(code=OperationResponse.NOT_LOGGED))
            )
            return False

        response = self.call_logout(active_account)
        if response.code != OperationResponse.SUCCEED:
            self._record_error(response, _LOGOUT_ERRORS)
            return False

        with self.accounts_lock:
            self.active_accounts.pop(login, None)
        return True

    def _account_from_session(
        self, login: str, response: OperationResponse
    ) -> OperationResponse:
        session = response.body
        if not isinstance(session, int):
            return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)
        account = Account(login)
        account.active_session = session
        account.init_data_storage(self._data_source())
        return OperationResponse(code=OperationResponse.SUCCEED, body=account)

    def _record_error(
        self,
        response: OperationResponse,
        passthrough: frozenset[int],
    ) -> None:
        if response.code in passthrough:
            error = response
        else:
            error = OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)
        self.register_exception(OperationException(error))

    def register_exception(self, exception: OperationException) -> None:
        with self.exceptions_lock:
            self.exceptions_list.append(exception)

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return list(self.exceptions_list)

    def _auth_source(self) -> IAuthorizationSource:
        if self.server_auth_data is None:
            raise OperationException(
                OperationResponse(code=OperationResponse.NULL_ARGUMENT)
            )
        return self.server_auth_data

    def _data_source(self) -> IAccountDataSource:
        if self.server_accounts_data is None:
            raise OperationException(
                OperationResponse(code=OperationResponse.NULL_ARGUMENT)
            )
        return self.server_accounts_data
