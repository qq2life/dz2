"""Вспомогательные функции для работы с файлами и данными."""

import json
import os

from .constants import DATA_DIR, META_FILE


def ensure_data_dir_exists() -> None:
    """
    Гарантирует существование директории для хранения данных таблиц.

    Если директории нет, она будет создана.
    """
    if not os.path.isdir(DATA_DIR):
        os.makedirs(DATA_DIR, exist_ok=True)


def load_metadata(filepath: str = META_FILE) -> dict:
    """
    Загружает метаданные из JSON-файла.

    Если файл отсутствует, возвращается пустой словарь.
    """
    try:
        with open(filepath, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return {}


def save_metadata(metadata: dict, filepath: str = META_FILE) -> None:
    """
    Сохраняет метаданные в JSON-файл.

    :param metadata: словарь с описанием таблиц
    """
    with open(filepath, "w", encoding="utf-8") as file:
        json.dump(metadata, file, ensure_ascii=False, indent=2)


def _table_filepath(table_name: str) -> str:
    """
    Возвращает путь к файлу с данными указанной таблицы.

    :param table_name: имя таблицы
    """
    ensure_data_dir_exists()
    return os.path.join(DATA_DIR, f"{table_name}.json")


def load_table_data(table_name: str) -> list[dict]:
    """
    Загружает данные таблицы из файла.

    Если файл не найден, возвращает пустой список.
    """
    filepath = _table_filepath(table_name)
    try:
        with open(filepath, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return []


def save_table_data(table_name: str, data: list[dict]) -> None:
    """
    Сохраняет данные таблицы в файл.

    :param table_name: имя таблицы
    :param data: список словарей-записей
    """
    filepath = _table_filepath(table_name)
    with open(filepath, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
