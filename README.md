# Домашнее задание 6 — статический анализ и CI

Клиент банковского API на Python для учебного Java-сервера (`server/HomeTask04Java.jar`),
подготовленный к домашнему заданию по статическому анализу и непрерывной интеграции.

Проект состоит из двух частей:

- `src/` — клиентская библиотека (`ru.hse`);
- `tests/` — модульные тесты на mock-объектах и интеграционные тесты,
  которые поднимают Java-сервер из `server/`.

## Локальный запуск

```bash
python -m venv .venv
. .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
pytest -q
```

Для интеграционных тестов нужна Java 17+ (в CI используется Temurin 21).
Если `java` в `PATH` указывает не на ту версию, задайте `JAVA_HOME`.

## Цепочка проверок

Проверки выполняются строго в порядке из Приложения 1 задания:

| № | Проверка | Команда |
|---|----------|---------|
| 1 | Форматирование | `black --check --diff src` |
| 2 | Стиль и базовые ошибки | `flake8 src --extend-ignore=CCR001` |
| 3 | Когнитивная сложность | `flake8 src --select=CCR001 --max-cognitive-complexity=7` |
| 4 | Статическая типизация | `pyrefly check` |
| 5 | Мёртвый код | `vulture src vulture_whitelist.py` |
| 6 | Уязвимости | `bandit -r src -f txt` |
| 7 | Тесты | `pytest -q` |

## CI

Файл `.github/workflows/static-analysis.yml` запускается на `push` и `pull_request`:
последовательно выполняет все проверки, сохраняет консольный вывод каждой из них
в markdown-отчёт, публикует его в summary запуска и загружает artifact
`static-analysis-report`.

Аналитическая часть отчёта о работе — в [REPORT.md](REPORT.md).
