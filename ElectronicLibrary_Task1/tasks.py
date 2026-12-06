"""Первая часть практики: вариант 42434, студент student_08."""
import io
import os
import re
import sys
import time
import traceback
from contextlib import redirect_stdout
from pathlib import Path
from urllib.parse import quote, quote_plus

import django
from django.db import OperationalError, connection, transaction

ROOT = Path(__file__).resolve().parent
if ROOT.name == "submission_task1":
    ROOT = ROOT.parent
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")


def print_rows(rows):
    for row in rows:
        print(" | ".join(str(value) for value in row))


def show_database():
    from library.models import AvailableTable, Book, BookCopy

    print("\nПодготовка. Проверка таблиц и связи")
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_user, current_database(), current_schema()")
        user, database, schema = cursor.fetchone()
        if user != "student_08" or database != "sql_practice":
            raise ValueError("Ожидалось подключение student_08 к sql_practice.")
        print(f"Пользователь: {user} | База: {database} | Схема: {schema}")

        cursor.execute(
            """
            SELECT n.nspname
            FROM pg_catalog.pg_class AS c
            JOIN pg_catalog.pg_namespace AS n ON n.oid = c.relnamespace
            WHERE c.oid = pg_catalog.to_regclass(%s)
            """,
            ["book_selection"],
        )
        personal_table = cursor.fetchone()
        if personal_table is None:
            raise ValueError("Личная таблица book_selection недоступна.")
        personal_schema = personal_table[0]
        if personal_schema in {"library", "information_schema", "pg_catalog"}:
            raise ValueError("book_selection найдена в общей или системной схеме.")

        print("\nДоступные таблицы (схема | имя | тип):")
        print_rows(AvailableTable.objects.order_by("table_schema", "table_name").values_list(
            "table_schema", "table_name", "table_type"
        ))

        for table_schema, table in (
            ("library", "books"), ("library", "copies"), (personal_schema, "book_selection")
        ):
            print(f"\nСтруктура {table_schema}.{table} (поле | тип | NULL | по умолчанию):")
            cursor.execute(
                """
                SELECT column_name, data_type, is_nullable, column_default, is_identity, is_generated
                FROM information_schema.columns
                WHERE table_schema = %s AND table_name = %s
                ORDER BY ordinal_position
                """,
                [table_schema, table],
            )
            columns = cursor.fetchall()
            print_rows(row[:4] for row in columns)

        required_extra = [
            name for name, _, nullable, default, identity, generated in columns
            if name != "book_id" and nullable == "NO" and default is None
            and identity == "NO" and generated == "NEVER"
        ]
        if required_extra:
            raise ValueError("В book_selection обязательны дополнительные поля: " + ", ".join(required_extra))
        constraints = connection.introspection.get_constraints(cursor, "book_selection")
        if not any(item["primary_key"] and item["columns"] == ["book_id"]
                   for item in constraints.values()):
            raise ValueError("Не подтверждён первичный ключ book_selection.book_id.")

    print("\nПервые пять книг (ID | название | автор | жанр | год):")
    print_rows(Book.objects.order_by("id").values_list(
        "id", "title", "author", "genre", "publication_year"
    )[:5])
    print("\nПервые пять записей об экземплярах (book_id | всего | доступно):")
    print_rows(BookCopy.objects.order_by("book_id").values_list(
        "book_id", "total_copies", "available_copies"
    )[:5])
    print("\nСвязь (Book.id | Book.title | BookCopy.book_id | доступно):")
    print_rows(BookCopy.objects.order_by("book_id").values_list(
        "book__id", "book__title", "book_id", "available_copies"
    )[:1])
    print("\nАвторы:", ", ".join(Book.objects.order_by("author").values_list("author", flat=True).distinct()))
    print("Жанры:", ", ".join(Book.objects.order_by("genre").values_list("genre", flat=True).distinct()))


def task1():
    from library.models import Book

    print("\n1. Книги Карамзина (ID | название)")
    authors = list(Book.objects.filter(author__icontains="Карамзин")
                   .order_by("author").values_list("author", flat=True).distinct())
    if not authors:
        raise ValueError("Карамзин не найден среди авторов каталога.")
    print("Запись автора в базе:", ", ".join(authors))
    print_rows(Book.objects.filter(author__in=authors).order_by("id").values_list("id", "title"))


def task2():
    from library.models import Book

    print("\n2. Пять самых поздних книг (ID | название | год)")
    books = Book.objects.order_by("-publication_year", "id")[:5]
    print_rows(books.values_list("id", "title", "publication_year"))


def task3():
    from library.models import Book

    print("\n3. Поэмы (ID | название | доступно экземпляров)")
    books = Book.objects.filter(genre="поэма")
    print_rows(books.order_by("id").values_list("id", "title", "bookcopy__available_copies"))


def task4():
    from library.models import Book

    print("\n4. Количество наименований книг в наличии")
    print(Book.objects.filter(bookcopy__available_copies__gt=0).count())


def task5():
    from library.models import Book, BookSelection

    print("\n5. Личная подборка «Рекомендую» (ID | название)")
    selected = list(Book.objects.order_by("id").values_list("id", "title")[:3])
    if len(selected) != 3:
        raise ValueError("В каталоге меньше трёх книг.")
    ids = [book_id for book_id, _ in selected]
    selection = BookSelection.objects.filter(book_id__in=ids)
    existing = set(selection.values_list("book_id", flat=True))
    # Первичный ключ и пропуск конфликтов защищают от повторных вставок.
    BookSelection.objects.bulk_create(
        [BookSelection(book_id=book_id) for book_id in ids], ignore_conflicts=True
    )
    saved = list(selection.order_by("book_id").values_list("book_id", flat=True))
    if saved != ids:
        raise ValueError("Проверка подборки: ожидаемые ID не найдены или есть дубликаты.")
    print_rows(selected)
    print("Уже были в подборке:", ", ".join(map(str, sorted(existing))) or "нет")
    print("Проверено: все три ID есть в личной таблице без дубликатов.")
    return ids


def main():
    from library.models import Book

    print("Электронная библиотека. Вариант 42434.")
    print("Книг в общем каталоге:", Book.objects.count())
    show_database()
    task1()
    task2()
    task3()
    task4()
    return task5()


def is_temporary(error):
    cause = error.__cause__ or error
    state = getattr(cause, "sqlstate", None)
    if state:
        return state in {"08000", "08001", "08003", "08006", "57P01", "57P02", "57P03"}
    message = str(cause).lower()
    permanent = ("authentication failed", "password", "no pg_hba", "10013",
                 "permission denied", "certificate verify failed")
    if any(item in message for item in permanent):
        return False
    return any(item in message for item in (
        "timeout", "timed out", "connection refused", "connection reset",
        "server closed the connection", "consuming input failed", "ssl syscall",
        "temporary failure", "network is unreachable", "connection is closed",
    ))


def print_traceback():
    # Сохраняем цепочку исключений и строки кода, не выводя локальные переменные.
    report = traceback.format_exc()
    secret = os.environ.get("NEON_PASSWORD")
    if secret:
        for value in sorted({secret, quote(secret, safe=""), quote_plus(secret), ascii(secret)[1:-1]},
                            key=len, reverse=True):
            report = report.replace(value, "[скрыто]")
    report = re.sub(r"(?i)(\b(?:password|neon_password)\s*=\s*)(?:'[^']*'|\"[^\"]*\"|\S+)",
                    r"\1[скрыто]", report)
    print(report, file=sys.stderr, end="", flush=True)


def save_results(ids, output):
    values = ", ".join(f"({book_id})" for book_id in ids)
    sql = (
        "-- Вариант 42434. Личная подборка «Рекомендую».\n"
        "INSERT INTO book_selection (book_id)\n"
        f"VALUES {values}\n"
        "ON CONFLICT (book_id) DO NOTHING;\n"
    )
    submission = ROOT / "submission_task1"
    submission.mkdir(exist_ok=True)
    (ROOT / "task5.txt").write_text(sql, encoding="utf-8")
    (submission / "task5.txt").write_text(sql, encoding="utf-8")
    (ROOT / "output.txt").write_text(output, encoding="utf-8")


def run():
    django.setup()
    delays = (2, 4, 8)
    for attempt in range(len(delays) + 1):
        output = io.StringIO()
        try:
            # Каталог, метаданные, задания и проверка подборки идут по одному соединению.
            with redirect_stdout(output), transaction.atomic():
                ids = main()
        except OperationalError as error:
            if attempt == len(delays) or not is_temporary(error):
                print(output.getvalue(), end="", flush=True)
                raise
            delay = delays[attempt]
            print(f"Временный сбой Neon. Повтор {attempt + 1} из {len(delays)} через {delay} с.",
                  file=sys.stderr, flush=True)
            print_traceback()
            connection.close()
            time.sleep(delay)
        except Exception:
            print(output.getvalue(), end="", flush=True)
            raise
        else:
            report = output.getvalue()
            print(report, end="", flush=True)
            # Файлы обновляются после успешного завершения транзакции.
            save_results(ids, report)
            return


def cli():
    try:
        run()
    except Exception:
        print_traceback()
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(cli())

