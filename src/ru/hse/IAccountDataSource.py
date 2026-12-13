from abc import ABC, abstractmethod

from ru.hse.OperationResponse import OperationResponse


class IAccountDataSource(ABC):
    @abstractmethod
    def withdraw(self, login: str, session: int, balance: float) -> OperationResponse:
        """Снимает ``balance`` со счёта ``login`` в сессии ``session``."""

    @abstractmethod
    def deposit(self, login: str, session: int, balance: float) -> OperationResponse:
        """Пополняет счёт ``login`` на ``balance`` в сессии ``session``."""

    @abstractmethod
    def get_balance(self, login: str, session: int) -> OperationResponse:
        """Возвращает баланс счёта ``login`` в сессии ``session``."""
