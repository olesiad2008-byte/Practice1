"""Сохранение результатов первой практики, вариант 42434."""

import argparse
import json
import os
import re
import sqlite3
import sys
from contextlib import closing
from datetime import date, time
from decimal import Decimal
from pathlib import Path
from uuid import UUID

DIRECTORY = Path(__file__).resolve().parent
ROOT = DIRECTORY.parent
DATABASE = DIRECTORY / "results.sqlite3"


def selection_ids():
    sql = (ROOT / "submission_task1" / "task5.txt").read_text(
        encoding="utf-8-sig"
    )
    match = re.search(
        r"\bVALUES\s*((?:\(\s*\d+\s*\)\s*,\s*)*\(\s*\d+\s*\))"
        r"\s*(?:ON\s+CONFLICT|;)",
        sql,
        re.IGNORECASE,
    )
    if not match:
        raise ValueError("Не удалось прочитать ID из task5.txt.")
    ids = sorted(map(int, re.findall(r"\d+", match[1])))
    if len(ids) != 3 or len(set(ids)) != 3:
        raise ValueError("В task5.txt ожидаются три разных ID.")
    return ids


def read_postgresql(ids):
    import django
    from django.db import connection, transaction

    sys.path.insert(0, str(ROOT))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    django.setup()

    from library.models import Book, BookSelection

    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                cursor.execute("SELECT current_user, current_database()")
                if cursor.fetchone() != ("student_08", "sql_practice"):
                    raise ValueError("Подключена другая учебная база или учётная запись.")

            authors = list(Book.objects.filter(author__icontains="Карамзин")
                           .order_by("author").values_list("author", flat=True).distinct())
            if not authors:
                raise ValueError("Карамзин не найден среди авторов каталога.")
            karamzin = list(Book.objects.filter(author__in=authors).order_by("id")
                            .values_list("id", "title"))
            latest = list(Book.objects.order_by("-publication_year", "id")
                          .values_list("id", "title", "publication_year")[:5])
            poems = list(Book.objects.filter(genre="поэма").order_by("id")
                         .values_list("id", "title", "bookcopy__available_copies"))
            available = Book.objects.filter(bookcopy__available_copies__gt=0).count()
            saved_ids = list(BookSelection.objects.filter(book_id__in=ids)
                             .order_by("book_id").values_list("book_id", flat=True))
            if saved_ids != ids:
                raise ValueError("Личная таблица не содержит все ID из task5.txt.")
            return karamzin, latest, poems, available, saved_ids
    finally:
        connection.close()


def read_archive(ids):
    """Читает сохранённый вывод первого прогона без подключения к Neon."""
    output = (ROOT / "output.txt").read_text(encoding="utf-8-sig")
    if "Вариант 42434." not in output or "Проверено: все три ID есть" not in output:
        raise ValueError("Архив не подтверждает результаты варианта 42434.")
    headers = list(re.finditer(r"(?m)^([1-5])\. [^\n]+$", output))
    if [int(header[1]) for header in headers] != list(range(1, 6)):
        raise ValueError("В архиве ожидаются пять последовательных разделов.")
    sections = [
        output[header.end():next_header.start() if next_header else len(output)]
        for header, next_header in zip(headers, [*headers[1:], None], strict=True)
    ]

    def book_rows(section):
        return [
            line.split(" | ") for line in section.splitlines()
            if re.match(r"^\d+ \| ", line)
        ]

    karamzin = [(int(book_id), title) for book_id, title in book_rows(sections[0])]
    latest = [(int(book_id), title, int(year))
              for book_id, title, year in book_rows(sections[1])]
    poems = [(int(book_id), title, None if count == "None" else int(count))
             for book_id, title, count in book_rows(sections[2])]
    saved_ids = [int(book_id) for book_id, _ in book_rows(sections[4])]
    if not all((karamzin, latest, poems)) or saved_ids != ids:
        raise ValueError("Архив неполон или ID подборки расходятся с task5.txt.")
    return karamzin, latest, poems, int(sections[3].strip()), saved_ids


def encode_extra(value):
    if isinstance(value, (date, time)):
        return value.isoformat()
    if isinstance(value, (Decimal, UUID)):
        return str(value)
    raise TypeError(f"Неподдерживаемый тип JSON: {type(value).__name__}")


def save_and_read(results):
    rows = [
        (number, json.dumps(result, ensure_ascii=False, default=encode_extra, allow_nan=False))
        for number, result in enumerate(results, 1)
    ]
    with closing(sqlite3.connect(DATABASE)) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS results (
                task_no INTEGER PRIMARY KEY,
                result_json TEXT NOT NULL
            )
        """)
        db.executemany("""
            INSERT INTO results (task_no, result_json) VALUES (?, ?)
            ON CONFLICT(task_no) DO UPDATE SET result_json = excluded.result_json
        """, rows)
        db.commit()

    with closing(sqlite3.connect(DATABASE.as_uri() + "?mode=ro", uri=True)) as db:
        read_back = db.execute(
            "SELECT task_no, result_json FROM results ORDER BY task_no"
        ).fetchall()
    if read_back != rows:
        raise ValueError("Содержимое SQLite после повторного открытия не совпало с записанным.")
    for number, payload in read_back:
        print(f"{number}. {json.dumps(json.loads(payload), ensure_ascii=False)}")
    print(f"Строк в SQLite после повторного открытия: {len(read_back)}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", action="store_true",
                        help="Использовать сохранённый фактический вывод первой практики.")
    args = parser.parse_args()
    ids = selection_ids()
    if args.archive:
        results = read_archive(ids)
        print("Источник: output.txt и submission_task1/task5.txt.")
    else:
        results = read_postgresql(ids)
        print("Источник: PostgreSQL (Neon).")
    save_and_read(results)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        cause = error.__cause__ or error
        reason = "WinError 10013" if "10013" in str(cause) else type(error).__name__
        print(f"FAIL — {reason}.", file=sys.stderr)
        sys.exit(1)
