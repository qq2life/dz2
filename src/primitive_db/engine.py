"""Игровой цикл, парсинг команд и взаимодействие с пользователем."""

import shlex

import prompt
from prettytable import PrettyTable

from .constants import PROMPT_PREFIX
from .core import (
    create_table,
    delete,
    drop_table,
    info,
    insert,
    list_tables,
    select,
    update,
)
from .parser import parse_simple_condition, parse_values_clause
from .utils import load_metadata, save_metadata


def print_help() -> None:
    """
    Печатает справочную информацию по доступным командам.
    """
    print("\n***Операции с данными***")
    print("Функции:")
    print(
        "<command> insert into <имя_таблицы> values "
        "(<значение1>, <значение2>, ...) - создать запись.",
    )
    print(
        "<command> select from <имя_таблицы> where <столбец> = <значение> "
        "- прочитать записи по условию.",
    )
    print("<command> select from <имя_таблицы> - прочитать все записи.")
    print(
        "<command> update <имя_таблицы> set <столбец1> = <новое_значение1> "
        "where <столбец_условия> = <значение_условия> - обновить запись.",
    )
    print(
        "<command> delete from <имя_таблицы> where <столбец> = <значение> "
        "- удалить запись.",
    )
    print("<command> info <имя_таблицы> - вывести информацию о таблице.")
    print("\n***База данных***")
    print("Функции:")
    print(
        "<command> create_table <имя_таблицы> <столбец1:тип> .. "
        "- создать таблицу",
    )
    print("<command> list_tables - показать список всех таблиц")
    print("<command> drop_table <имя_таблицы> - удалить таблицу")
    print("\nОбщие команды:")
    print("<command> exit - выход из программы")
    print("<command> help - справочная информация\n")


def welcome() -> None:
    """
    Печатает приветственное сообщение и базовую справку.
    """
    print("\n***Примитивная база данных***\n")
    print("***")
    print("<command> exit - выйти из программы")
    print("<command> help - справочная информация")


def _print_table(rows: list[dict]) -> None:
    """
    Выводит список записей в виде таблицы с помощью PrettyTable.
    """
    if not rows:
        print("Нет данных для отображения.")
        return

    field_names = list(rows[0].keys())
    table = PrettyTable()
    table.field_names = field_names

    for row in rows:
        table.add_row([row.get(name) for name in field_names])

    print(table)


def run() -> None:
    """
    Главная функция, реализующая цикл обработки команд пользователя.
    """
    welcome()

    while True:
        metadata = load_metadata()
        user_input = prompt.string(PROMPT_PREFIX)

        if user_input is None:
            continue

        user_input = user_input.strip()
        if not user_input:
            continue

        if user_input == "exit":
            break

        if user_input == "help":
            print_help()
            continue

        try:
            tokens = shlex.split(user_input)
        except ValueError:
            print(f"Некорректное значение: {user_input}. Попробуйте снова.")
            continue

        if not tokens:
            continue

        command = tokens[0]

        # --- Команды управления таблицами ---
        if command == "create_table":
            if len(tokens) < 3:
                print(
                    "Некорректное значение: не хватает аргументов. "
                    "Попробуйте снова.",
                )
                continue
            table_name = tokens[1]
            columns = tokens[2:]
            new_metadata = create_table(metadata, table_name, columns)
            if new_metadata is not None:
                save_metadata(new_metadata)
            continue

        if command == "drop_table":
            if len(tokens) != 2:
                print("Некорректное значение: неверное количество аргументов.")
                continue
            table_name = tokens[1]
            new_metadata = drop_table(metadata, table_name)
            if new_metadata is not None:
                save_metadata(new_metadata)
            continue

        if command == "list_tables":
            list_tables(metadata)
            continue

        if command == "info":
            if len(tokens) != 2:
                print("Некорректное значение: неверное количество аргументов.")
                continue
            table_name = tokens[1]
            info(metadata, table_name)
            continue

        # --- CRUD-операции ---
        if command == "insert":
            # Ожидаемый формат:
            # insert into <имя_таблицы> values (<значения>)
            if len(tokens) < 5 or tokens[1] != "into":
                print(
                    f"Некорректное значение: {user_input}. Попробуйте снова.",
                )
                continue
            if "values" not in tokens:
                print(
                    f"Некорректное значение: {user_input}. Попробуйте снова.",
                )
                continue

            table_name = tokens[2]
            values_index = tokens.index("values")
            raw_values = " ".join(tokens[values_index + 1 :])

            try:
                values = parse_values_clause(raw_values)
            except ValueError as exc:
                print(f"Некорректное значение: {exc}. Попробуйте снова.")
                continue

            insert(metadata, table_name, values)
            continue

        if command == "select":
            # Форматы:
            # select from <таблица>
            # select from <таблица> where <столбец> = <значение>
            if len(tokens) < 3 or tokens[1] != "from":
                print(
                    f"Некорректное значение: {user_input}. Попробуйте снова.",
                )
                continue

            table_name = tokens[2]
            where_clause = None

            if len(tokens) > 3:
                if len(tokens) < 6 or tokens[3] != "where":
                    print(
                        f"Некорректное значение: {user_input}. "
                        "Попробуйте снова.",
                    )
                    continue
                condition_text = " ".join(tokens[4:])
                try:
                    where_clause = parse_simple_condition(condition_text)
                except ValueError as exc:
                    print(f"Некорректное значение: {exc}. Попробуйте снова.")
                    continue

            rows = select(metadata, table_name, where_clause)
            if rows is not None:
                _print_table(rows)
            continue

        if command == "update":
            # Формат:
            # update <таблица> set <столбец> = <значение> where <столбец> = <значение>
            if len(tokens) < 8 or tokens[2] != "set":
                print(
                    f"Некорректное значение: {user_input}. Попробуйте снова.",
                )
                continue

            table_name = tokens[1]

            if "where" not in tokens:
                print(
                    f"Некорректное значение: {user_input}. Попробуйте снова.",
                )
                continue

            where_index = tokens.index("where")
            set_text = " ".join(tokens[3:where_index])
            where_text = " ".join(tokens[where_index + 1 :])

            try:
                set_clause = parse_simple_condition(set_text)
                where_clause = parse_simple_condition(where_text)
            except ValueError as exc:
                print(f"Некорректное значение: {exc}. Попробуйте снова.")
                continue

            update(metadata, table_name, set_clause, where_clause)
            continue

        if command == "delete":
            # Формат:
            # delete from <таблица> where <столбец> = <значение>
            if len(tokens) < 6 or tokens[1] != "from":
                print(
                    f"Некорректное значение: {user_input}. Попробуйте снова.",
                )
                continue
            if "where" not in tokens:
                print(
                    f"Некорректное значение: {user_input}. Попробуйте снова.",
                )
                continue

            table_name = tokens[2]
            where_index = tokens.index("where")
            where_text = " ".join(tokens[where_index + 1 :])

            try:
                where_clause = parse_simple_condition(where_text)
            except ValueError as exc:
                print(f"Некорректное значение: {exc}. Попробуйте снова.")
                continue

            delete(metadata, table_name, where_clause)
            continue

        # --- Неизвестная команда ---
        print(f"Функции {command} нет. Попробуйте снова.")
