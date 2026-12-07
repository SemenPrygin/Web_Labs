from .db import connect
from .errors import RuleError


# одни и те же поля для чтения и возврата после записи
BOOK_COLUMNS = "id, owner_id, title, author, copies, available"
LOAN_COLUMNS = "id, book_id, borrowed_at, returned_at"
PROFILE_COLUMNS = "id, email, name"


class Accounts:
    def create(self, email, name, password_hash):
        with connect() as db:
            return db.execute(
                f"INSERT INTO accounts (email, name, password_hash) VALUES (%s, %s, %s) "
                f"RETURNING {PROFILE_COLUMNS}", (email, name, password_hash)
            ).fetchone()

    def get_by_email(self, email):
        with connect() as db:
            return db.execute(
                "SELECT id, password_hash FROM accounts WHERE email = %s", (email,)
            ).fetchone()

    def create_session(self, token_hash, account_id, seconds, old_hash):
        with connect() as db:
            # заодно чистим просроченные сессии и старую сессию из cookie
            db.execute("DELETE FROM sessions WHERE expires_at <= now() OR token_hash = %s", (old_hash,))
            db.execute(
                "INSERT INTO sessions VALUES (%s, %s, now() + %s * interval '1 second')",
                (token_hash, account_id, seconds),
            )

    def get_profile(self, token_hash):
        with connect() as db:
            # просроченная сессия уже не подойдет
            return db.execute(
                "SELECT a.id, a.email, a.name FROM accounts a JOIN sessions s ON s.account_id = a.id "
                "WHERE s.token_hash = %s AND s.expires_at > now()", (token_hash,)
            ).fetchone()

    def update_profile(self, account_id, name):
        with connect() as db:
            return db.execute(
                f"UPDATE accounts SET name = %s WHERE id = %s RETURNING {PROFILE_COLUMNS}",
                (name, account_id),
            ).fetchone()

    def delete_session(self, token_hash):
        with connect() as db:
            db.execute("DELETE FROM sessions WHERE token_hash = %s", (token_hash,))


class Library:
    def list_books(self, author, offset, limit):
        with connect() as db:
            # если автора не ввели, просто выдаем страницу списка
            return db.execute(
                f"SELECT {BOOK_COLUMNS} FROM books WHERE (%s = '' OR lower(author) = lower(%s)) "
                "ORDER BY id LIMIT %s OFFSET %s", (author, author, limit, offset)
            ).fetchall()

    def get_book(self, book_id):
        with connect() as db:
            return db.execute(f"SELECT {BOOK_COLUMNS} FROM books WHERE id = %s", (book_id,)).fetchone()

    def create_book(self, account_id, title, author, copies):
        with connect() as db:
            return db.execute(
                f"INSERT INTO books (owner_id, title, author, copies, available) "
                f"VALUES (%s, %s, %s, %s, %s) RETURNING {BOOK_COLUMNS}",
                (account_id, title, author, copies, copies),
            ).fetchone()

    def lock_book(self, db, book_id):
        # держим строку до конца транзакции, чтобы не выдать последнюю книгу два раза
        book = db.execute(
            f"SELECT {BOOK_COLUMNS} FROM books WHERE id = %s FOR UPDATE", (book_id,)
        ).fetchone()
        if book is None:
            raise RuleError(404, "book_not_found", "Книга не найдена")
        return book

    def update_book(self, book_id, account_id, title, author, copies):
        with connect() as db:
            book = self.lock_book(db, book_id)
            if book["owner_id"] != account_id:
                raise RuleError(403, "book_forbidden", "Менять книгу может её владелец")
            borrowed = book["copies"] - book["available"]  # сколько уже на руках
            if copies < borrowed:
                raise RuleError(409, "copies_in_use", "Уже выдано больше экземпляров")
            return db.execute(
                f"UPDATE books SET title = %s, author = %s, copies = %s, available = %s "
                f"WHERE id = %s RETURNING {BOOK_COLUMNS}",
                (title, author, copies, copies - borrowed, book_id),
            ).fetchone()

    def delete_book(self, book_id, account_id):
        with connect() as db:
            book = self.lock_book(db, book_id)
            if book["owner_id"] != account_id:
                raise RuleError(403, "book_forbidden", "Удалять книгу может её владелец")
            db.execute("DELETE FROM books WHERE id = %s", (book_id,))

    def borrow(self, account_id, book_id):
        with connect() as db:
            book = self.lock_book(db, book_id)
            if book["available"] == 0:
                raise RuleError(409, "no_copies", "Свободных экземпляров нет")
            # уменьшаем остаток и записываем выдачу в одной транзакции
            db.execute("UPDATE books SET available = available - 1 WHERE id = %s", (book_id,))
            return db.execute(
                f"INSERT INTO loans (book_id, account_id) VALUES (%s, %s) RETURNING {LOAN_COLUMNS}",
                (book_id, account_id),
            ).fetchone()

    def get_loan(self, account_id, loan_id, db=None):
        # если соединение уже открыто, используем его же
        if db is None:
            with connect() as db:
                return self.get_loan(account_id, loan_id, db)
        loan = db.execute(
            f"SELECT {LOAN_COLUMNS} FROM loans WHERE id = %s AND account_id = %s",
            (loan_id, account_id),
        ).fetchone()
        if loan is None:
            raise RuleError(404, "loan_not_found", "Выдача не найдена")
        return loan

    def return_book(self, account_id, loan_id):
        with connect() as db:
            loan = self.get_loan(account_id, loan_id, db)
            # как при выдаче, сначала блокируем строку книги
            self.lock_book(db, loan["book_id"])
            saved = db.execute(
                f"UPDATE loans SET returned_at = now() WHERE id = %s AND returned_at IS NULL "
                f"RETURNING {LOAN_COLUMNS}", (loan_id,)
            ).fetchone()
            if saved is None:
                # книгу уже вернули, остаток второй раз не трогаем
                return self.get_loan(account_id, loan_id, db)
            db.execute("UPDATE books SET available = available + 1 WHERE id = %s", (loan["book_id"],))
            return saved

    def list_loans(self, account_id, limit):
        with connect() as db:
            # через JOIN сразу берем название, иначе был бы запрос на каждую книгу
            return db.execute(
                "SELECT l.id, l.book_id, l.borrowed_at, l.returned_at, b.title "
                "FROM loans l JOIN books b ON b.id = l.book_id WHERE l.account_id = %s "
                "ORDER BY l.borrowed_at DESC, l.id DESC LIMIT %s", (account_id, limit)
            ).fetchall()
