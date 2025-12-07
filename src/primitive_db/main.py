#!/usr/bin/env python3
"""Точка входа в приложение примитивной базы данных."""

from .engine import run


def main() -> None:
    """
    Основная функция для запуска приложения.

    Используется как entry point для консольных скриптов `project` и `database`.
    """
    print("DB project is running!")
    run()


if __name__ == "__main__":
    main()
