"""Модуль с декораторами и функцией замыкания для кэширования."""

import time


def handle_db_errors(func):
    """
    Декоратор для обработки типичных ошибок работы с базой данных.

    Обрабатываются FileNotFoundError, KeyError, ValueError и любые другие
    исключения, для которых выводится общее сообщение.
    """

    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except FileNotFoundError:
            print(
                "Ошибка: Файл данных не найден. "
                "Возможно, база данных не инициализирована.",
            )
        except KeyError as exc:
            name = exc.args[0]
            print(f'Ошибка: Таблица или столбец "{name}" не существует.')
        except ValueError as exc:
            message = str(exc)
            if message.startswith("Таблица "):
                # Сообщение об ошибке, сформированное бизнес-логикой
                print(f"Ошибка: {message}")
            else:
                print(f"Некорректное значение: {message}. Попробуйте снова.")
        except Exception as exc:  # noqa: BLE001
            print(f"Произошла непредвиденная ошибка: {exc}")

    return wrapper


def confirm_action(action_name: str):
    """
    Фабрика декораторов для подтверждения опасных действий.

    Перед выполнением декорируемой функции задаётся вопрос пользователю.
    Если ответ отличен от 'y', операция отменяется.
    """

    def decorator(func):
        def wrapper(*args, **kwargs):
            print(
                f'Вы уверены, что хотите выполнить "{action_name}"? [y/n]: ',
                end="",
            )
            answer = input().strip().lower()
            if answer != "y":
                print("Операция отменена пользователем.")
                return None
            return func(*args, **kwargs)

        return wrapper

    return decorator


def log_time(func):
    """
    Декоратор для измерения времени выполнения функции.

    После завершения функции выводится сообщение с временем работы.
    """

    def wrapper(*args, **kwargs):
        start = time.monotonic()
        result = func(*args, **kwargs)
        duration = time.monotonic() - start
        print(
            f"Функция {func.__name__} выполнилась за {duration:.3f} секунд.",
        )
        return result

    return wrapper


def create_cacher():
    """
    Создаёт функцию cache_result с замыканием словаря-кэша.

    cache_result(key, value_func) проверяет наличие ключа в кэше:
    - если есть, возвращает значение из кэша;
    - если нет, вызывает value_func, сохраняет результат и возвращает его.
    """
    cache: dict = {}

    def cache_result(key, value_func):
        if key in cache:
            return cache[key]
        value = value_func()
        cache[key] = value
        return value

    return cache_result
