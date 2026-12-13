from abc import ABC, abstractmethod

from ru.hse.OperationResponse import OperationResponse


class IAuthorizationSource(ABC):
    @abstractmethod
    def register(self, login: str, password: str) -> OperationResponse:
        """Регистрирует пользователя и открывает сессию."""

    @abstractmethod
    def login(self, login: str, password: str) -> OperationResponse:
        """Открывает сессию для существующего пользователя."""

    @abstractmethod
    def logout(self, login: str, active_session: int) -> OperationResponse:
        """Закрывает сессию ``active_session`` пользователя ``login``."""

    @abstractmethod
    def ping(self, host: str, retry_count: int) -> bool:
        """Проверяет доступность сервера, делая до ``retry_count`` попыток."""
