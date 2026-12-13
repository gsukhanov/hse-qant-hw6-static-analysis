# Отчёт по домашнему заданию 6 — статический анализ и CI

**Репозиторий:** <https://github.com/gsukhanov/hse-qant-hw6-static-analysis>
**Рабочий процесс:** `.github/workflows/static-analysis.yml`
**Пример успешного запуска:** <https://github.com/gsukhanov/hse-qant-hw6-static-analysis/actions/runs/49150286822>

Отчёт состоит из двух частей:

- **фактическая** — формируется автоматически в GitHub Actions при каждом запуске
  и публикуется как artifact `static-analysis-report` (файлы `static-analysis-report.md`,
  `static-analysis-report.json` и сырые логи всех проверок), а также выводится
  в summary запуска;
- **аналитическая** — этот файл: разбор исходных ошибок, показания «до/после»
  и обоснование каждого изменения кода и конфигурации.

## 1. Исходное состояние

Исходный код взят из архива задания без изменений (коммит `ab302cd`). Проект
представляет собой клиент банковского API (`src/ru/hse`) и набор модульных и
интеграционных тестов (`tests/ru/hse`). Интеграционные тесты поднимают
Java-сервер `server/HomeTask04Java.jar`.

Исходное состояние не собиралось и не проходило ни одну проверку:

| Проверка | Результат «до» |
|----------|----------------|
| `black --check --diff src` | код возврата 123: 7 файлов нужно переформатировать, 1 файл не разбирается |
| `flake8 src --extend-ignore=CCR001` | 56 замечаний, включая `E999` |
| `flake8 src --select=CCR001 --max-cognitive-complexity=7` | 4 превышения порога |
| `pyrefly check` | 39 ошибок |
| `vulture src` | 38 замечаний + ошибка разбора `AccountManager.py` |
| `bandit -r src` | 12 проблем (3 Low, 6 Medium, 3 High), `AccountManager.py` пропущен |
| `pytest -q` | 0 тестов выполнено: 4 ошибки коллекции |

Ключевая причина — повреждённая структура `AccountManager.py`: методы
`call_register`, `call_login`, `call_logout`, `logout`, `register_exception` и
`get_exceptions` оказались вне класса, из-за чего интерпретатор падал ещё на
импорте:

```text
E   File "src/ru/hse/client/AccountManager.py", line 117
E     def call_login(self, login: str, password: str) -> OperationResponse:
E                                                                          ^
E   IndentationError: unindent does not match any outer indentation level
```

Поэтому `pytest` не мог даже собрать тесты, а `black`, `flake8` и `pyrefly`
видели синтаксическую ошибку вместо содержательного анализа этого файла.
Остальные ошибки были замаскированы этой поломкой: после восстановления
структуры проявились отсутствующие импорты, неверные вызовы, мёртвый код и
уязвимости.

## 2. Пошаговый разбор проверок

### 2.1. black — форматирование

**До:**

```text
error: cannot format .../AccountManager.py: failed to parse source file AST:
       unindent does not match any outer indentation level (line 117)
would reformat .../Account.py
would reformat .../ApiClient.py
would reformat .../Client.py
would reformat .../IAccountDataSource.py
would reformat .../IAuthorizationSource.py
would reformat .../OperationException.py
would reformat .../OperationResponse.py
7 files would be reformatted, 3 files would be left unchanged, 1 file would fail to reformat.
```

**Что сделано.** После восстановления структуры `AccountManager` и удаления
мёртвого кода исходники отформатированы `black` с настройками по умолчанию
(длина строки 88). Форматирование не меняет семантику: тесты до и после
показывают одинаковое поведение.

**После:**

```text
All done! ✨ 🍰 ✨
11 files would be left unchanged.
```

`black` — единственная проверка, у которой в задании не указан каталог;
выбрана `src`, потому что остальные пять проверок по Приложению 1 тоже
относятся к `src`, а тесты анализируются отдельно (`vulture tests`,
`bandit -r tests`).

### 2.2. flake8 — стиль и базовые ошибки

**До:** 56 замечаний.

| Код | Кол-во | Причина |
|-----|--------|---------|
| `E501` | 35 | строки длиннее 79 символов |
| `F401` | 7 | неиспользуемые импорты: `string`, `Optional`, `Union`, `javaobj`, `JavaInt`, `closing`, `urlencode` |
| `W292` | 7 | нет перевода строки в конце файла |
| `F821` | 2 | неопределённые имена `random` и `timeout` |
| `E203` | 1 | пробел перед `:` в срезе (стиль black) |
| `E305` | 1 | недостаточно пустых строк после определения |
| `E999` | 1 | `IndentationError` в `AccountManager.py` |
| `E303` | 1 | лишние пустые строки |
| `W293` | 1 | пробелы в пустой строке |

**Что сделано.**

- `F401`: удалены импорты, которые действительно нигде не использовались.
  `Optional`/`Union` в `OperationResponse` были не нужны, `javaobj` и `JavaInt`
  дублировали `from javaobj import load`.
- `F821`: `random` использовался для генерации `_private_key`, а сам ключ нигде
  не читался (мёртвое поле, см. 2.5) — поле и импорт удалены. Блок
  `if timeout == -999: time.sleep("5")` в `ApiClient.withdraw` был недостижим
  (имя `timeout` нигде не определено) и удалён.
- `E501`, `W292`, `E303`, `W293`, `E305`: устранены `black` и разбиение длинных
  сигнатур/присваиваний статических ответов.
- `E999`: восстановлена структура класса `AccountManager`.
- `E203`: единственное правило, отключённое в `.flake8`. Оно конфликтует с
  форматированием black (`string[ind + 1 :]`); это стандартная связка
  black + flake8, а не подавление содержательной ошибки.

**Обоснование `.flake8`.** В файле заданы только два параметра:
`max-line-length = 88` (black форматирует под 88, а не под 79 — иначе
`black --check` и `flake8` принципиально несовместимы) и
`extend-ignore = E203` (стандартное исключение для black). Правило `CCR001`
в конфигурации не отключается: его отключает только явный
`--extend-ignore=CCR001` в команде из Приложения 1, чтобы шаг 3 мог отдельно
проверить когнитивную сложность.

**После:** вывод пуст, код возврата 0.

### 2.3. flake8-cognitive-complexity — когнитивная сложность

**До:**

```text
src/ru/hse/Account.py:25:5: CCR001 Cognitive complexity is too high (11 > 7)
src/ru/hse/Account.py:49:5: CCR001 Cognitive complexity is too high (8 > 7)
src/ru/hse/Account.py:69:5: CCR001 Cognitive complexity is too high (9 > 7)
src/ru/hse/OperationResponse.py:56:5: CCR001 Cognitive complexity is too high (8 > 7)
```

**Что сделано.**

- `Account.withdraw/deposit/get_balance` (11/8/9) — повторяющийся разбор кода
  ответа вынесен в `_translate` и `_with_balance`. Каждый метод теперь содержит
  только две проверки предусловий и один вызов `_translate`; сложность
  `_translate` — 5.
- `OperationResponse.from_string` (8) — разбор строки разделён на
  `from_string` (ловля ошибок) и `_parse_result_string` (линейный разбор через
  `str.partition` и ранние `return`).
- Дополнительно снижена сложность `AccountManager` и `ApiClient`: обработка
  кодов ошибок вынесена в `_record_error` и `frozenset`-константы, HTTP-запросы
  объединены в `_post`, а `ping` — в `_resolve_target`/`_can_connect`.

Поведение методов сохранено: для `SUCCEED`/`NO_MONEY` по-прежнему требуется
`float`-тело, иначе возвращается `INCORRECT_RESPONSE`; `UNDEFINED_ERROR`
пробрасывается как есть; `CONNECTION_ERROR`, `NOT_LOGGED`, `INCORRECT_SESSION`
возвращают соответствующие предопределённые ответы; неизвестный код
превращается в `INCORRECT_RESPONSE`.

**После:** вывод пуст, код возврата 0.

### 2.4. pyrefly — статическая типизация

**До:** 39 ошибок.

| Тип | Кол-во | Пример |
|-----|--------|--------|
| `missing-attribute` | 17 | `AccountManager` не имеет `call_login`, `register_exception`, `get_exceptions` |
| `parse-error` | 6 | следствие `IndentationError` в `AccountManager.py` |
| `bad-return` | 4 | функции объявлены возвращающими значение, но путь без `return` |
| `unknown-name` | 2 | `random`, `timeout` |
| `bad-argument-count` | 2 | `OperationException(код, тело)` вместо одного аргумента |
| `unexpected-keyword` | 2 | `OperationException(code=..., body=...)` |
| `unsupported-operation` | 1 | `self._private_key = [None] * 256`, затем запись `str` |
| `not-callable` | 1 | `return sb()` — вызов строки |
| `bad-function-definition` | 1 | `def helper_function()` без `self` в классе |
| `missing-argument` | 1 | `OperationException.__init__` без обязательного `resp` |
| `bad-argument-type` | 1 | `time.sleep("5")` |
| `bad-override-param-name` | 1 | `ApiClient.deposit(..., amount)` против `balance` в интерфейсе |

**Что сделано.**

- Восстановлена структура `AccountManager`: все методы снова являются методами
  класса, `OperationException` вызывается с одним аргументом-ответом.
- Убран `_private_key` (мёртвое поле) — исчезли `unknown-name` и
  `unsupported-operation`.
- `OperationResponse.__str__` возвращает строку, а не вызывает её.
- Удалён мёртвый `helper_function` с недостижимым `print`.
- `OperationResponse` получил явные аннотации типов, `from_string` — разбор без
  неявных `Any`-путей.
- `ApiClient.deposit` переименован в `balance` в соответствии с
  `IAccountDataSource.deposit`; все публичные методы размечены типами
  (`str`, `int`, `float`, `Optional`, `OperationResponse`).
- Для `requests` добавлен пакет заглушек `types-requests` в
  `requirements-dev.txt`: это убирает предупреждение `untyped-import`, а не
  подавляет ошибку. Сам `pyrefly.toml` из архива не изменён: в нём остались
  `project-includes`, `search-path`, `untyped-def-behavior` и включённые
  проверки (`bad-index`, `bad-argument-type`, `bad-argument-count`,
  `bad-override-param-name`, `bad-return`, `missing-attribute`).

**После:**

```text
INFO 0 errors
```

### 2.5. vulture — мёртвый код

**До:** 38 замечаний (35 «unused» и 3 стопроцентных: недостижимый код и
невыполнимое условие) плюс ошибка разбора `AccountManager.py`.

**Реальный мёртвый код, удалённый из `src`:**

| Место | Что было | Почему мёртвый |
|-------|----------|----------------|
| `Account.__init__` | `_private_key` из 256 элементов | поле нигде не читается; генерация через `random` давала ещё и B311 |
| `Account.deposit` | `return 42` после `return` | недостижимая строка |
| `OperationResponse.from_string` | `elif False: return 42` | невыполнимая ветка |
| `OperationResponse.helper_function` | функция + `print` после `return` | не вызывается, `print` недостижим |
| `OperationResponse.to_result_string` / `_response_to_string` | сериализация через `pickle` | не вызывается ни одним сценарием клиента (клиент общается JSON, сервер — Java), а парная десериализация уже использовала `javaobj`; `pickle` давал B403 |
| `ApiClient.ping_server` | запуск `ping -1` | не объявлен в интерфейсе и не вызывается |
| импорты `string`, `closing`, `urlencode`, `javaobj`, `JavaInt`, `Optional`, `Union` | — | не используются |

`OperationResponse.from_string` (режимы 1/2/3) и `_response_from_string`
оставлены: это реальный путь разбора ответов Java-сервера, он используется
`ApiClient` и проверен на живом сервере.

**Ложные срабатывания, занесённые в `vulture_whitelist.py`:**

| Элемент | Почему не мёртвый |
|---------|-------------------|
| `Client`, `Client.get_account_manager` | публичный фасад библиотеки; используется тестами и внешним кодом |
| `ApiClient.ping`, `IAuthorizationSource.ping` | метод интерфейса и его реализация; вызывается потребителем |
| 11 предопределённых `OperationResponse.*_RESPONSE` | публичные константы протокола, повторяют синглтоны серверной модели и доступны снаружи |

Белый список содержит только эти элементы; массового отключения проверок нет.

**После:** `vulture src vulture_whitelist.py` завершается с кодом 0 и пустым
выводом.

### 2.6. bandit — уязвимости

**До:** 12 проблем, `AccountManager.py` пропущен из-за синтаксической ошибки.

| Код | Кол-во | Суть | Исправление |
|-----|--------|------|-------------|
| `B311` | 1 | `random.Random` для ключевого материала | поле `_private_key` удалено как мёртвое; `random` больше не используется |
| `B403` | 1 | `import pickle` | удалён вместе с мёртвым `_response_to_string` |
| `B404` | 1 | `import subprocess` | `ping` переписан на `socket.create_connection`, `subprocess` удалён |
| `B602` | 2 | `Popen(..., shell=True)` с подстановкой `host` | тот же перевод `ping` на сокеты; shell больше не используется |
| `B113` | 6 | `requests` без `timeout` | все запросы идут через `_post` с `timeout=30` |
| `B501` | 1 | `verify=False` | параметр удалён, проверка TLS-сертификата включена |

После первого прохода появилось ещё одно замечание `B107` (значение по
умолчанию `password=""`), которое также исправлено удалением неиспользуемого
значения по умолчанию. Итог — 0 проблем:

```text
Test results:
    No issues identified.
```

Ни одного `# nosec` в проекте нет: все замечания исправлены кодом.

### 2.7. pytest — тесты

**До:** 4 ошибки коллекции, 0 выполненных тестов (импорт `AccountManager`
падал с `IndentationError`).

**После:** `71 passed`.

Причина, по которой исходные тесты не могли пройти даже с исправленным
клиентом, — контракт Java-сервера:

- HSQLDB выдаёт идентификаторы сессий начиная с 0, поэтому у первого
  зарегистрированного пользователя `active_session == 0`. Проверка
  `assert account.active_session` в двух интеграционных тестах считала 0
  отсутствием сессии. Она заменена на `assert account.active_session is not None`.
- `AccountManager.call_logout` проверял сессию через `if not session`, то есть
  тоже считал 0 невалидной сессией. Заменено на `if session is None`.
- Интеграционный fixture запускал сервер на фиксированном порту 7000 и ждал
  только открытия TCP-порта. На CI порт 7000 мог быть занят, а Javalin
  начинает принимать соединения раньше, чем регистрирует маршруты: запрос
  `/register` получал 404. Теперь fixture выбирает свободный порт, передаёт его
  серверу аргументом, ждёт HTTP-готовность `GET /` (200) и только потом
  запускает тесты. Дополнительно поддержан `JAVA_HOME`, а вывод сервера
  печатается при teardown для диагностики.
- В тестах удалены 42 неиспользуемых присваивания (46 строк): `encoded_password`,
  `encodedIncorrect`, `manager`, `init_balance`, `data_source`, `start_balance`,
  ошибочное `a.activeSession = ...` и переменные, которые использовались только
  в этих присваиваниях. Ни один `assert` и ни один сценарий при этом не изменён.

## 3. GitHub Actions

Файл `.github/workflows/static-analysis.yml`:

- запускается на `push`, `pull_request` и вручную (`workflow_dispatch`);
- ставит Python 3.12, зависимости проекта и анализаторы, Java 21 (Temurin)
  для интеграционных тестов;
- последовательно выполняет ровно 7 шагов: `black`, `flake8`,
  `flake8-cognitive-complexity`, `pyrefly`, `vulture`, `bandit`, `pytest`;
- каждый шаг пишет полный консольный вывод в `reports/NN-*.log` и код возврата
  в `reports/NN-*.status`, а затем завершается с этим же кодом;
- шаги 2–7 помечены `if: always()`, чтобы после падения ранней проверки
  остальные всё равно выполнились и отчёт был полным. Это **не** подавление
  ошибок: шаг завершается своим реальным ненулевым кодом, job становится
  красным, а финальный `scripts/check_status.py` дополнительно проверяет все
  статусы. Ни `continue-on-error: true`, ни `|| true` в workflow нет;
- `scripts/build_report.py` собирает `reports/static-analysis-report.md`,
  `static-analysis-report.json` и сводку, публикует markdown в
  `$GITHUB_STEP_SUMMARY`;
- `actions/upload-artifact@v7` загружает каталог `reports/` как artifact
  `static-analysis-report` (доступен на странице запуска);
- финальный шаг падает, если хотя бы одна проверка не вернула 0.

Пример фактического отчёта: artifact запуска
<https://github.com/gsukhanov/hse-qant-hw6-static-analysis/actions/runs/49150286822>
(все 7 шагов — зелёные).

## 4. Дополнительный анализ `tests/`

### 4.1. vulture по тестам

| Состояние | Замечаний (порог 60%) | Замечаний (порог 100%) |
|-----------|------------------------|------------------------|
| до чистки | 117 | 0 |
| после удаления мёртвых локальных переменных | 83 | 0 |

Оставшиеся 83 замечания — ложные срабатывания:

- все 83 — `unused attribute 'return_value'/'side_effect'`: vulture не
  понимает, что это настройка `unittest.mock`, а не чтение атрибута;
  pytest-фикстура `server_for_tests` после чистки переменных больше не
  попадает в отчёт.

На пороге 100% (только стопроцентно достоверные находки) тесты чистые.
Vulture указал 32 неиспользуемые локальные переменные; с учётом каскада
(переменные, которые использовались только в удалённых присваиваниях) всего
удалено 42 присваивания (46 строк). После этого остались только
mock-атрибуты.

### 4.2. bandit по тестам

`bandit -r tests` находит 181 проблему, все — Low:

| Код | Кол-во | Оценка |
|-----|--------|--------|
| `B101` | 142 | `assert` в тестах — ожидаемая конструкция, не уязвимость |
| `B105` | 32 | строковые пароли `somePassword` в тестовых данных — фикстуры, не секреты |
| `B110` | 2 | `try/except/pass` в teardown сервера — подавление ошибок остановки процесса |
| `B311` | 2 | `randint` для уникальных логинов — не криптография |
| `B404` | 1 | импорт `subprocess` в тестовом fixture |
| `B603` | 1 | запуск Java-сервера в тестовом fixture |
| `B310` | 1 | `urlopen` к фиксированному `127.0.0.1` в ожидании готовности сервера |

Это ожидаемые для тестового кода срабатывания; проверка `bandit` по `src`
(шаг 6 цепочки) даёт 0 проблем.

## 5. Обоснование изменений конфигурации

| Файл | Изменение | Обоснование |
|------|-----------|-------------|
| `.flake8` | добавлен: `max-line-length=88`, `extend-ignore=E203` | согласование с black; E203 — стандартное исключение для срезов black. Разрешено Приложением 1 |
| `requirements-dev.txt` | добавлен: точные версии анализаторов и `types-requests` | воспроизводимость локального и CI-запуска; заглушки типов для `requests` |
| `vulture_whitelist.py` | добавлен: публичный API и константы протокола | отделяет ложные срабатывания от мёртвого кода; разрешено Приложением 1 |
| `pyrefly.toml` | **не изменён** | требование задания — использовать конфигурацию из архива |
| `pytest.ini` | **не изменён** | `testpaths`, шаблоны файлов/классов/функций и `pythonpath = "src"` уже корректны |
| `requirements.txt` | **не изменён** | зависимости проекта не менялись |
| `.github/workflows/static-analysis.yml` | добавлен | автоматизация цепочки и отчёта |
| `scripts/*.py` | добавлены | сборка markdown/JSON-отчёта и финальная проверка статусов |

Подавлений `# noqa`, `# type: ignore`, `# nosec` в проекте нет. Все
содержательные замечания исправлены в коде; конфигурация менялась только там,
где это разрешено заданием и обосновано выше.

## 6. Итог

| № | Проверка | «До» | «После» |
|---|----------|------|---------|
| 1 | black | 123 (7 reformat + 1 parse error) | 0 |
| 2 | flake8 | 56 замечаний | 0 |
| 3 | cognitive complexity | 4 превышения | 0 |
| 4 | pyrefly | 39 ошибок | 0 |
| 5 | vulture | 38 замечаний | 0 |
| 6 | bandit | 12 проблем | 0 |
| 7 | pytest | 0 тестов, 4 ошибки коллекции | 71 passed |

Фактическая часть подтверждается artifact `static-analysis-report` успешного
запуска GitHub Actions; аналитическая часть — этим документом.

## Приложение. Локальное воспроизведение

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt

black --check --diff src
flake8 src --extend-ignore=CCR001
flake8 src --select=CCR001 --max-cognitive-complexity=7
pyrefly check
vulture src vulture_whitelist.py
bandit -r src -f txt
pytest -q
```

Для интеграционных тестов нужна Java 17+; если `java` в `PATH` указывает не на
ту версию, задайте `JAVA_HOME`.
