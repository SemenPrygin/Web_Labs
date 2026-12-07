from pathlib import Path

import psycopg
from psycopg.rows import dict_row

from .config import DATABASE_URL


def connect():
    # строки из postgres получаем словарями, так удобнее обращаться к полям
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=3)


def migrate():
    folder = Path(__file__).resolve().parents[1] / "migrations"
    with connect() as db:
        # блокировка чтобы два запуска не применяли одну миграцию одновременно
        db.execute("SELECT pg_advisory_xact_lock(6012026)")
        db.execute("CREATE TABLE IF NOT EXISTS migrations (name text PRIMARY KEY)")
        for file in sorted(folder.glob("*.sql")):
            if db.execute("SELECT 1 FROM migrations WHERE name = %s", (file.name,)).fetchone():
                continue  # этот файл уже применяли
            db.execute(file.read_text(encoding="utf-8"))
            db.execute("INSERT INTO migrations (name) VALUES (%s)", (file.name,))
            print(f"Миграция {file.name}")


if __name__ == "__main__":
    migrate()
