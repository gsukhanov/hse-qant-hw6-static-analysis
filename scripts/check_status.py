"""Завершает job с ошибкой, если хотя бы одна проверка вернула ненулевой код."""

import sys

from checks import CHECKS, read_status


def main() -> int:
    failed = []
    for check in CHECKS:
        status = read_status(check["id"])
        if status is None:
            print(f"НЕ ЗАПУСКАЛАСЬ: {check['tool']} ({check['id']})")
            failed.append(check["id"])
        elif status != 0:
            print(f"ОШИБКА {status}: {check['tool']} ({check['id']})")
            failed.append(check["id"])
        else:
            print(f"OK: {check['tool']} ({check['id']})")

    if failed:
        print(f"\nНеуспешные проверки: {', '.join(failed)}")
        return 1
    print("\nВсе проверки завершились с кодом 0.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
