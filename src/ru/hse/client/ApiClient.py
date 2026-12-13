import socket
from typing import Optional
from urllib.parse import urlparse

import requests

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse

_DEFAULT_TIMEOUT_SECONDS = 30.0
_PING_TIMEOUT_SECONDS = 2.0


class ApiClient(IAccountDataSource, IAuthorizationSource):
    def __init__(self, url: str) -> None:
        self.connection_uri = url
        self.timeout = _DEFAULT_TIMEOUT_SECONDS

    def _post(self, path: str, payload: dict[str, object]) -> OperationResponse:
        try:
            response = requests.post(
                f"{self.connection_uri}{path}",
                json=payload,
                timeout=self.timeout,
            )
            response.raise_for_status()
            return OperationResponse.from_string(response.text)
        except requests.ConnectionError as error:
            return OperationResponse(OperationResponse.CONNECTION_ERROR, str(error))
        except requests.RequestException as error:
            return OperationResponse(OperationResponse.UNDEFINED_ERROR, str(error))

    def withdraw(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._post(
            "/account/withdraw",
            {"login": login, "session": session, "amount": balance},
        )

    def deposit(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._post(
            "/account/deposit",
            {"login": login, "session": session, "amount": balance},
        )

    def get_balance(self, login: str, session: int) -> OperationResponse:
        return self._post("/account/balance", {"login": login, "session": session})

    def register(self, login: str, password: str) -> OperationResponse:
        return self._post("/register", {"login": login, "password": password})

    def login(self, login: str, password: str) -> OperationResponse:
        return self._post("/login", {"login": login, "password": password})

    def logout(self, login: str, active_session: int) -> OperationResponse:
        return self._post(
            "/account/logout",
            {"login": login, "session": active_session},
        )

    def ping(self, host: str, retry_count: int = 1) -> bool:
        """Проверяет TCP-доступность API-сервера (замена ICMP ping)."""
        target = self._resolve_target(host)
        if target is None:
            return False
        for _ in range(max(retry_count, 1)):
            if self._can_connect(target):
                return True
        return False

    def _resolve_target(self, host: str) -> Optional[tuple[str, int]]:
        parsed_host = urlparse(host if "://" in host else f"//{host}")
        parsed_uri = urlparse(self.connection_uri)
        hostname = parsed_host.hostname or parsed_uri.hostname
        if hostname is None:
            return None
        default_port = 443 if parsed_uri.scheme == "https" else 80
        return hostname, parsed_host.port or parsed_uri.port or default_port

    @staticmethod
    def _can_connect(target: tuple[str, int]) -> bool:
        try:
            with socket.create_connection(target, timeout=_PING_TIMEOUT_SECONDS):
                return True
        except OSError:
            return False
