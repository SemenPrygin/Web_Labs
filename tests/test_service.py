from unittest.mock import Mock

import pytest
from psycopg.errors import ForeignKeyViolation, UniqueViolation

from app.errors import RuleError
from app.models import AccountInput, BookInput
from app.repository import Accounts, Library
from app.security import check_password, hash_password, hash_token
from app.service import AccountService, BookService


@pytest.mark.parametrize("title, copies", [("Кн", 1), ("я" * 120, 100)])
def test_book_limits(title, copies):
    assert BookInput(title=title, author="Автор", copies=copies).copies == copies


def test_password_hash():
    saved = hash_password("library-test-password")
    assert saved != hash_password("library-test-password")
    assert check_password("library-test-password", saved)
    assert not check_password("wrong-password", saved)


def test_session_uses_a_hash():
    repo = Mock(spec=Accounts)
    creds = AccountInput(email="reader@example.com", password="library-test-password")
    repo.get_by_email.return_value = {"id": 3, "password_hash": hash_password(creds.password)}
    token = AccountService(repo).login(creds, "previous_token")
    assert token != "previous_token"
    assert repo.create_session.call_args.args[0] == hash_token(token)
    assert repo.create_session.call_args.args[3] == hash_token("previous_token")


def test_missing_book():
    repo = Mock(spec=Library)
    repo.get_book.return_value = None
    with pytest.raises(RuleError) as error:
        BookService(repo).get_book(7)
    assert error.value.status == 404
    repo.get_book.assert_called_once_with(7)


def test_duplicate_is_translated():
    repo = Mock(spec=Library)
    repo.create_book.side_effect = UniqueViolation()
    data = BookInput(title="Мастер и Маргарита", author="М. Булгаков", copies=2)
    with pytest.raises(RuleError) as error:
        BookService(repo).create_book(1, data)
    assert error.value.code == "book_exists"
    repo.create_book.assert_called_once_with(1, "Мастер и Маргарита", "М. Булгаков", 2)


def test_book_with_history_returns_conflict():
    repo = Mock(spec=Library)
    repo.delete_book.side_effect = ForeignKeyViolation()
    with pytest.raises(RuleError) as error:
        BookService(repo).delete_book(7, 2)
    assert error.value.code == "book_has_history"
    repo.delete_book.assert_called_once_with(7, 2)
