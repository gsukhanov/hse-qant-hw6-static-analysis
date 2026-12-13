"""Белый список vulture для намеренно публичных элементов API.

Vulture анализирует только статические ссылки внутри проекта и не видит
потребителей библиотеки (тесты, внешний код, Java-совместимый протокол).
Каждая запись ниже — элемент, который обязан остаться частью публичного
контракта, а не мёртвый код.
"""

from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.ApiClient import ApiClient
from ru.hse.client.Client import Client

# Клиентский фасад используется тестами и внешним кодом.
Client
Client.get_account_manager

# Метод проверки доступности сервера объявлен в интерфейсе и реализован
# в ApiClient; внутри репозитория его вызывает только внешний потребитель.
ApiClient.ping
IAuthorizationSource.ping

# Предопределённые ответы — публичные константы протокола. Они повторяют
# набор синглтонов серверной (Java) модели и доступны потребителям библиотеки.
OperationResponse.ACCOUNT_MANAGER_RESPONSE
OperationResponse.NO_USER_INCORRECT_PASSWORD_RESPONSE
OperationResponse.UNDEFINED_ERROR_RESPONSE
OperationResponse.NOT_LOGGED_RESPONSE
OperationResponse.INCORRECT_SESSION_RESPONSE
OperationResponse.SUCCEED_RESPONSE
OperationResponse.NO_MONEY_RESPONSE
OperationResponse.ENCODING_ERROR_RESPONSE
OperationResponse.ALREADY_INITIATED_RESPONSE
OperationResponse.NULL_ARGUMENT_EXCEPTION
OperationResponse.CONNECTION_ERROR_RESPONSE
