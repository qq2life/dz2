"""Модуль для разбора простых выражений WHERE / SET / VALUES."""

from typing import Any


def parse_values_clause(raw_values: str) -> list[str]:
    """
    Разбирает часть команды вида:
    values ("Sergei", 28, true)

    Ожидается строка в виде "(...)", внутри — значения, разделённые запятыми.
    Строковые значения должны быть в кавычках.
    """
    text = raw_values.strip()
    if not (text.startswith("(") and text.endswith(")")):
        raise ValueError(raw_values)
    inner = text[1:-1]
    parts = [part.strip() for part in inner.split(",")]

    cleaned: list[str] = []
    for part in parts:
        if (
            (part.startswith('"') and part.endswith('"'))
            or (part.startswith("'") and part.endswith("'"))
        ):
            cleaned.append(part[1:-1])
        else:
            cleaned.append(part)
    return cleaned


def parse_simple_condition(text: str) -> dict[str, Any]:
    """
    Разбирает условие вида:
    age = 28
    name = "Sergei"

    Возвращает словарь {<имя_столбца>: <значение_как_строка>}.
    Преобразование типов выполняется позже, в бизнес-логике.
    """
    if "=" not in text:
        raise ValueError(text)
    left, right = text.split("=", 1)
    column = left.strip()
    value = right.strip()
    if (
        (value.startswith('"') and value.endswith('"'))
        or (value.startswith("'") and value.endswith("'"))
    ):
        value = value[1:-1]
    return {column: value}
