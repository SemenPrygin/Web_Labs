from time import perf_counter

from app.db import connect


def main():
    with connect() as db:
        # наполняем временные таблицы, чтобы замер не зависел от книг в каталоге
        db.execute("""
            CREATE TEMP TABLE demo_readers (id integer PRIMARY KEY);
            CREATE TEMP TABLE demo_loans (
                id integer PRIMARY KEY, reader_id integer REFERENCES demo_readers(id)
            );
            INSERT INTO demo_readers SELECT id FROM generate_series(1, 100) AS id;
            INSERT INTO demo_loans
                SELECT id, (id - 1) / 5 + 1 FROM generate_series(1, 500) AS id;
        """)

        start = perf_counter()
        readers = db.execute("SELECT id FROM demo_readers ORDER BY id").fetchall()
        separate = []
        # здесь как раз N+1, отдельно читаем выдачи каждого читателя
        for reader in readers:
            separate.extend(db.execute(
                "SELECT reader_id, id FROM demo_loans WHERE reader_id = %s ORDER BY id",
                (reader["id"],),
            ).fetchall())
        separate_ms = (perf_counter() - start) * 1000

        start = perf_counter()
        joined = db.execute(
            "SELECT r.id AS reader_id, l.id FROM demo_readers r "
            "JOIN demo_loans l ON l.reader_id = r.id ORDER BY r.id, l.id"
        ).fetchall()
        joined_ms = (perf_counter() - start) * 1000
        assert separate == joined  # проверяем что JOIN вернул те же строки

    print(f"Readers: {len(readers)}. Loans: {len(joined)}.")
    print(f"Separate queries: {len(readers) + 1}, {separate_ms:.2f} ms")
    print(f"JOIN: 1 query, {joined_ms:.2f} ms")
    print("Both results match.")


if __name__ == "__main__":
    main()
