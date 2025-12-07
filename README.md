# Примитивная база данных

Учебный консольный проект на Python: примитивная база данных с поддержкой
таблиц, CRUD-операций, декораторов и простого кэширования.

Автор: **Лозовой Кирилл Вадимович**  
Группа: **М25-555**  
Почта: **lozo-kirill@yandex.ru**

## Установка зависимостей

Через Makefile:

```bash
make install
```

Или напрямую через poetry:

```bash
poetry install
```

## Запуск приложения

**Вариант 1 — через poetry:**

```bash
poetry run project
# или
poetry run database
```

**Вариант 2 — после установки пакета в систему:**

```bash
make build
make package-install
project
# или
database
```

## Управление таблицами

```text
create_table <имя_таблицы> <столбец1:тип> <столбец2:тип> .. - создать таблицу
list_tables - показать список всех таблиц
drop_table <имя_таблицы> - удалить таблицу
help - справочная информация
exit - выход из программы
```

## CRUD-операции

```text
insert into <имя_таблицы> values (<значение1>, <значение2>, ...) - создать запись
select from <имя_таблицы> - прочитать все записи
select from <имя_таблицы> where <столбец> = <значение> - выборка по условию
update <имя_таблицы> set <столбец> = <новое_значение> where <столбец_условия> = <значение_условия> - обновить записи
delete from <имя_таблицы> where <столбец> = <значение> - удалить записи
info <имя_таблицы> - показать информацию о таблице
```

Пример сценария:

```text
create_table users name:str age:int is_active:bool
insert into users values ("Sergei", 28, true)
select from users
select from users where age = 28
update users set age = 29 where name = "Sergei"
delete from users where ID = 1
info users
drop_table users
```

## Asciinema

## 🎥 Демонстрация работы проекта

[![asciicast](https://asciinema.org/a/YGCaPiPKX9WpR1I0R81CECUoX.svg)](https://asciinema.org/a/YGCaPiPKX9WpR1I0R81CECUoX)
