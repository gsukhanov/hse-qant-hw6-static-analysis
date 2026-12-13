"""Формирует markdown- и JSON-отчёт по результатам цепочки проверок."""

import json
import os
import platform
import sys
from datetime import datetime, timezone

from checks import CHECKS, REPORTS_DIR, read_log, read_status

REPORT_MD = REPORTS_DIR / "static-analysis-report.md"
REPORT_JSON = REPORTS_DIR / "static-analysis-report.json"


def _fence(text: str) -> str:
    marker = "````" if "```" in text else "```"
    return f"{marker}text\n{text}\n{marker}"


def _status_label(status: int | None) -> str:
    if status is None:
        return "не запускалась"
    if status == 0:
        return "успех"
    return f"ошибка (код {status})"


def _environment() -> dict[str, str]:
    repository = os.getenv("GITHUB_REPOSITORY", "local")
    server_url = os.getenv("GITHUB_SERVER_URL", "https://github.com")
    run_id = os.getenv("GITHUB_RUN_ID")
    run_url = f"{server_url}/{repository}/actions/runs/{run_id}" if run_id else ""
    return {
        "repository": repository,
        "commit": os.getenv("GITHUB_SHA", "local"),
        "run_url": run_url,
        "platform": platform.platform(),
        "python": platform.python_version(),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def build_report() -> int:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    env = _environment()
    results = [
        {
            "id": check["id"],
            "tool": check["tool"],
            "title": check["title"],
            "command": check["command"],
            "exit_code": read_status(check["id"]),
        }
        for check in CHECKS
    ]
    failed = [result for result in results if result["exit_code"] != 0]

    lines = [
        "# Отчёт о статическом анализе и тестировании",
        "",
        "Отчёт сформирован автоматически в GitHub Actions.",
        "",
        f"- Репозиторий: `{env['repository']}`",
        f"- Коммит: `{env['commit']}`",
        f"- Запуск: {env['run_url'] or 'локальный запуск'}",
        f"- Платформа: `{env['platform']}`",
        f"- Python: `{env['python']}`",
        f"- Сформирован: `{env['generated_at']}`",
        "",
        f"**Итог: {'все проверки пройдены' if not failed else 'есть неуспешные проверки'}.**",
        "",
        "## Сводка",
        "",
        "| № | Инструмент | Проверка | Команда | Код | Результат |",
        "|---|------------|----------|---------|-----|-----------|",
    ]
    for index, result in enumerate(results, start=1):
        code = result["exit_code"]
        code_text = "—" if code is None else str(code)
        icon = "✅" if code == 0 else ("⚠️" if code is None else "❌")
        lines.append(
            f"| {index} | `{result['tool']}` | {result['title']} | "
            f"`{result['command']}` | {code_text} | {icon} {_status_label(code)} |"
        )

    lines.extend(["", "## Подробный вывод проверок", ""])
    for index, check in enumerate(CHECKS, start=1):
        status = read_status(check["id"])
        log = read_log(check["id"])
        lines.extend(
            [
                f"### {index}. {check['tool']} — {check['title']}",
                "",
                f"Команда: `{check['command']}`",
                "",
                f"Код возврата: **{_status_label(status)}**",
                "",
                _fence(log if log else "_Вывод пуст._"),
                "",
            ]
        )

    REPORT_MD.write_text("\n".join(lines), encoding="utf-8")
    REPORT_JSON.write_text(
        json.dumps(
            {"environment": env, "checks": results, "success": not failed},
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Отчёт записан: {REPORT_MD}")
    print(f"JSON записан: {REPORT_JSON}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(build_report())
