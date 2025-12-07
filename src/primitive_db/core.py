"""Бизнес-логика для работы с таблицами и CRUD-операциями."""

from typing import Any

from src.decorators import (
    confirm_action,
    create_cacher,
    handle_db_errors,
    log_time,
)

from .constants import ID_COLUMN_NAME, ID_COLUMN_TYPE, VALID_TYPES
from .utils import load_table_data, save_table_data

# Кэшер для результатов SELECT
_select_cache = create_cacher()


def _parse_columns(columns: list[str]) -> list[list[str]]:
    """
    Разбирает список строк вида "name:type" в структуру [[name, type], ...].

    Выполняется базовая валидация типов столбцов.
    """
    parsed: list[list[str]] = []
    for column in columns:
        if ":" not in column:
            raise ValueError(column)
        name, type_name = column.split(":", 1)
        name = name.strip()
        type_name = type_name.strip()
        if type_name not in VALID_TYPES:
            raise ValueError(type_name)
        parsed.append([name, type_name])
    return parsed


def _get_table_schema(metadata: dict, table_name: str) -> list[list[str]]:
    """
    Возвращает схему таблицы (список [имя, тип]).

    Если таблицы нет в метаданных, выбрасывается KeyError.
    """
    if table_name not in metadata:
        raise KeyError(table_name)
    return metadata[table_name]["columns"]


@handle_db_errors
def create_table(metadata: dict, table_name: str, columns: list[str]) -> dict | None:
    """
    Создаёт новую таблицу.

    Автоматически добавляет столбец ID:int в начало, если пользователь
    не указал его явно. При успехе возвращает обновлённые метаданные.
    """
    if table_name in metadata:
        raise ValueError(f'Таблица "{table_name}" уже существует.')

    user_columns = _parse_columns(columns)
    full_columns: list[list[str]] = [[ID_COLUMN_NAME, ID_COLUMN_TYPE]]

    # Не дублируем ID, если пользователь указал его вручную
    for name, type_name in user_columns:
        if name == ID_COLUMN_NAME:
            continue
        full_columns.append([name, type_name])

    metadata[table_name] = {"columns": full_columns}

    columns_str = ", ".join(f"{name}:{type_name}" for name, type_name in full_columns)
    print(
        f'Таблица "{table_name}" успешно создана со столбцами: {columns_str}',
    )
    return metadata


@handle_db_errors
@confirm_action("удаление таблицы")
def drop_table(metadata: dict, table_name: str) -> dict | None:
    """
    Удаляет таблицу из метаданных и очищает её файл данных.

    При успехе возвращает обновлённые метаданные.
    """
    if table_name not in metadata:
        raise KeyError(table_name)

    metadata.pop(table_name)
    # Очищаем данные таблицы
    save_table_data(table_name, [])
    print(f'Таблица "{table_name}" успешно удалена.')
    return metadata


@handle_db_errors
def list_tables(metadata: dict) -> None:
    """
    Выводит список всех существующих таблиц.

    Если таблиц нет, сообщает об этом.
    """
    if not metadata:
        print("Таблиц пока нет.")
        return
    for name in metadata:
        print(f"- {name}")


def _convert_value(raw: str, type_name: str) -> Any:
    """
    Преобразует строку в значение нужного типа (int, bool, str).

    Некорректные значения вызывают ValueError.
    """
    if type_name == "int":
        try:
            return int(raw)
        except ValueError as exc:
            raise ValueError(raw) from exc
    if type_name == "bool":
        lowered = raw.lower()
        if lowered in {"true", "1"}:
            return True
        if lowered in {"false", "0"}:
            return False
        raise ValueError(raw)
    if type_name == "str":
        return raw
    raise ValueError(type_name)


def _generate_new_id(rows: list[dict]) -> int:
    """
    Генерирует новый ID на основе уже существующих записей.

    Если записей нет, возвращается 1.
    """
    if not rows:
        return 1
    max_id = max(int(row.get(ID_COLUMN_NAME, 0)) for row in rows)
    return max_id + 1


@handle_db_errors
@log_time
def insert(metadata: dict, table_name: str, values: list[str]) -> None:
    """
    Добавляет новую запись в указанную таблицу.

    Количество значений должно совпадать с количеством столбцов без учёта ID.
    """
    schema = _get_table_schema(metadata, table_name)
    non_id_schema = [column for column in schema if column[0] != ID_COLUMN_NAME]

    if len(values) != len(non_id_schema):
        raise ValueError(
            f"Ожидалось {len(non_id_schema)} значений, получено {len(values)}",
        )

    table_data = load_table_data(table_name)

    row: dict[str, Any] = {}
    row[ID_COLUMN_NAME] = _generate_new_id(table_data)

    for (col_name, type_name), raw_value in zip(
        non_id_schema,
        values,
        strict=True,
    ):
        converted = _convert_value(raw_value, type_name)
        row[col_name] = converted

    table_data.append(row)
    save_table_data(table_name, table_data)

    print(
    f'Запись с ID={row[ID_COLUMN_NAME]} успешно добавлена '
    f'в таблицу "{table_name}".'
    )


def _filter_rows(table_data: list[dict], where_clause: dict | None) -> list[dict]:
    """
    Фильтрует список записей по условию WHERE.

    Если условие не задано, возвращает все записи.
    """
    if where_clause is None:
        return list(table_data)
    key, value = next(iter(where_clause.items()))
    return [row for row in table_data if row.get(key) == value]


@handle_db_errors
@log_time
def select(
    metadata: dict,
    table_name: str,
    where_clause: dict | None = None,
) -> list[dict] | None:
    """
    Возвращает список записей таблицы, удовлетворяющих условию WHERE.

    При использовании кэша одинаковые запросы обрабатываются быстрее.
    """
    _ = _get_table_schema(metadata, table_name)  # проверка существования таблицы

    table_data = load_table_data(table_name)

    cache_key = (
        table_name,
        None if where_clause is None else tuple(sorted(where_clause.items())),
        len(table_data),
    )

    def compute():
        return _filter_rows(table_data, where_clause)

    result = _select_cache(cache_key, compute)
    return result


@handle_db_errors
@log_time
def update(
    metadata: dict,
    table_name: str,
    set_clause: dict,
    where_clause: dict,
) -> None:
    """
    Обновляет записи таблицы по условию WHERE.

    Значения автоматически приводятся к типам, заданным в схеме таблицы.
    """
    schema = _get_table_schema(metadata, table_name)
    schema_map = {name: type_name for name, type_name in schema}

    table_data = load_table_data(table_name)
    filtered = _filter_rows(table_data, where_clause)

    if not filtered:
        print("Подходящих записей не найдено.")
        return

    for row in table_data:
        if row not in filtered:
            continue
        for col_name, new_raw_value in set_clause.items():
            if col_name not in schema_map:
                raise KeyError(col_name)
            if col_name == ID_COLUMN_NAME:
                raise ValueError("ID нельзя изменять")
            col_type = schema_map[col_name]
            row[col_name] = _convert_value(str(new_raw_value), col_type)

    save_table_data(table_name, table_data)

    ids = ", ".join(str(row[ID_COLUMN_NAME]) for row in filtered)
    print(f'Записи с ID={ids} в таблице "{table_name}" успешно обновлены.')


@handle_db_errors
@confirm_action("удаление записей")
@log_time
def delete(
    metadata: dict,
    table_name: str,
    where_clause: dict,
) -> None:
    """
    Удаляет записи таблицы по условию WHERE.

    Перед выполнением запрашивает подтверждение пользователя.
    """
    _ = _get_table_schema(metadata, table_name)  # проверка существования таблицы
    table_data = load_table_data(table_name)
    filtered = _filter_rows(table_data, where_clause)

    if not filtered:
        print("Подходящих записей не найдено.")
        return

    remaining = [row for row in table_data if row not in filtered]
    save_table_data(table_name, remaining)

    ids = ", ".join(str(row[ID_COLUMN_NAME]) for row in filtered)
    print(f"Записи с ID={ids} успешно удалены из таблицы {table_name}.")


@handle_db_errors
def info(metadata: dict, table_name: str) -> None:
    """
    Выводит информацию о таблице: схему и количество записей.
    """
    schema = _get_table_schema(metadata, table_name)
    table_data = load_table_data(table_name)

    columns_str = ", ".join(f"{name}:{type_name}" for name, type_name in schema)
    print(f"Таблица: {table_name}")
    print(f"Столбцы: {columns_str}")
    print(f"Количество записей: {len(table_data)}")
