"""Единое описание цепочки проверок для отчёта и финального контроля."""

from pathlib import Path

REPORTS_DIR = Path("reports")

# Порядок элементов соответствует Приложению 1 задания.
CHECKS = [
    {
        "id": "01-black",
        "tool": "black",
        "title": "Проверка форматирования",
        "command": "black --check --diff src",
    },
    {
        "id": "02-flake8",
        "tool": "flake8",
        "title": "Линтер стиля и базовых ошибок",
        "command": "flake8 src --extend-ignore=CCR001",
    },
    {
        "id": "03-ccr",
        "tool": "flake8-cognitive-complexity",
        "title": "Когнитивная сложность",
        "command": (
            "flake8 src --select=CCR001 --max-cognitive-complexity=7"
        ),
    },
    {
        "id": "04-pyrefly",
        "tool": "pyrefly",
        "title": "Статическая типизация",
        "command": "pyrefly check",
    },
    {
        "id": "05-vulture",
        "tool": "vulture",
        "title": "Поиск мёртвого кода",
        "command": "vulture src vulture_whitelist.py",
    },
    {
        "id": "06-bandit",
        "tool": "bandit",
        "title": "Сканер уязвимостей",
        "command": "bandit -r src -f txt",
    },
    {
        "id": "07-pytest",
        "tool": "pytest",
        "title": "Модульные и интеграционные тесты",
        "command": "pytest -q",
    },
]


def read_status(check_id: str) -> int | None:
    """Возвращает код возврата проверки или None, если она не запускалась."""
    status_file = REPORTS_DIR / f"{check_id}.status"
    if not status_file.is_file():
        return None
    try:
        return int(status_file.read_text(encoding="utf-8").strip())
    except ValueError:
        return None


def read_log(check_id: str) -> str:
    log_file = REPORTS_DIR / f"{check_id}.log"
    if not log_file.is_file():
        return ""
    return log_file.read_text(encoding="utf-8", errors="replace").rstrip()
