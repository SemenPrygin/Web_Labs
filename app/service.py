import secrets

from psycopg.errors import ForeignKeyViolation, UniqueViolation

from .config import SESSION_SECONDS
from .errors import RuleError
from .security import check_password, hash_password, hash_token


class AccountService:
    def __init__(self, repository):
        self.repository = repository

    def register(self, data):
        # почту приводим к одному виду, а пароль сразу хешируем
        try:
            return self.repository.create(data.email.lower(), data.name, hash_password(data.password))
        except UniqueViolation as error:
            raise RuleError(409, "email_taken", "Этот email уже используется") from error

    def login(self, data, old_token=None):
        account = self.repository.get_by_email(data.email.lower())
        # проверку пароля делаем даже если такой почты нет
        dummy = "00" * 16 + ":" + "00" * 32
        saved = account["password_hash"] if account else dummy
        if not check_password(data.password, saved) or not account:
            raise RuleError(401, "bad_credentials", "Неверная почта или пароль")
        token = secrets.token_urlsafe(32)  # сам токен уйдет в cookie, в БД только хеш
        old_hash = hash_token(old_token) if old_token else None
        self.repository.create_session(hash_token(token), account["id"], SESSION_SECONDS, old_hash)
        return token

    def profile(self, token):
        profile = self.repository.get_profile(hash_token(token)) if token else None
        if profile is None:
            raise RuleError(401, "login_required", "Войдите в аккаунт")
        return profile

    def update_profile(self, account_id, name):
        return self.repository.update_profile(account_id, name)

    def logout(self, token):
        if token:
            self.repository.delete_session(hash_token(token))


class BookService:
    def __init__(self, repository):
        self.repository = repository

    def list_books(self, author, offset, limit):
        return self.repository.list_books(author, offset, limit)

    def get_book(self, book_id):
        book = self.repository.get_book(book_id)
        if book is None:
            raise RuleError(404, "book_not_found", "Книга не найдена")
        return book

    def create_book(self, account_id, data):
        try:
            return self.repository.create_book(account_id, data.title, data.author, data.copies)
        except UniqueViolation as error:
            raise RuleError(409, "book_exists", "Такая книга уже есть") from error

    def update_book(self, book_id, account_id, data):
        try:
            return self.repository.update_book(book_id, account_id, data.title, data.author, data.copies)
        except UniqueViolation as error:
            raise RuleError(409, "book_exists", "Такая книга уже есть") from error

    def delete_book(self, book_id, account_id):
        try:
            self.repository.delete_book(book_id, account_id)
        except ForeignKeyViolation as error:
            # оставляем книгу, если на нее еще ссылается история выдач
            raise RuleError(409, "book_has_history", "У книги уже есть история выдач") from error

    def borrow(self, account_id, book_id):
        try:
            return self.repository.borrow(account_id, book_id)
        except UniqueViolation as error:
            raise RuleError(409, "already_borrowed", "Вы уже взяли эту книгу") from error

    def return_book(self, account_id, loan_id):
        return self.repository.return_book(account_id, loan_id)
