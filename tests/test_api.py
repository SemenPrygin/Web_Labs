import logging
import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from psycopg.conninfo import conninfo_to_dict

from app import db
from app.main import app, get_books
from app.service import BookService


BOOK = {"title": "Капитанская дочка", "author": "А. Пушкин", "copies": 1}
PASSWORD = "library-demo-password"


@pytest.fixture
def real_db(monkeypatch):
    dsn = os.getenv("TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("нужна отдельная PostgreSQL TEST_DATABASE_URL")
    # перед очисткой проверяем что это правда тестовая база
    assert conninfo_to_dict(dsn).get("dbname", "").endswith("_test")
    monkeypatch.setattr(db, "DATABASE_URL", dsn)
    db.migrate()
    with db.connect() as connection:
        connection.execute("TRUNCATE loans, books, sessions, accounts RESTART IDENTITY")


def client():
    return TestClient(app, base_url="https://testserver")


def sign_in(browser, username):
    data = {"email": f"{username}@example.com", "password": PASSWORD}
    account = browser.post("/api/accounts", json={**data, "name": username})
    assert account.status_code == 201
    login = browser.post("/api/sessions", json=data)
    assert login.status_code == 204
    return account, login


def make_book(browser, **changes):
    response = browser.post("/api/books", json={**BOOK, **changes})
    assert response.status_code == 201
    return response.headers["Location"], response.json()["id"]


def test_openapi_and_health():
    browser = client()
    assert browser.get("/api/health").json() == {"ok": True}
    schema = browser.get("/api/openapi.json").json()
    assert {"get", "post"} <= schema["paths"]["/api/books"].keys()
    assert {"get", "put", "delete"} <= schema["paths"]["/api/books/{book_id}"].keys()
    assert "201" in schema["paths"]["/api/books"]["post"]["responses"]
    assert "security" not in schema["paths"]["/api/sessions"]["post"]
    assert "security" not in schema["paths"]["/api/sessions/current"]["delete"]
    assert schema["paths"]["/api/profile"]["get"]["security"]
    assert browser.get("/api/missing").status_code == 404
    assert browser.patch("/api/books").status_code == 405


def test_server_error_has_same_id_in_logs(caplog, monkeypatch):
    service = Mock(spec=BookService)
    service.list_books.side_effect = RuntimeError("искусственный отказ БД")
    monkeypatch.setitem(app.dependency_overrides, get_books, lambda: service)
    with caplog.at_level(logging.ERROR):
        response = client().get("/api/books")
    body = response.json()
    assert response.status_code == 500
    assert body["code"] == "internal_error"
    assert body["message"] == "Ошибка сервера"
    assert body["request_id"] == response.headers["X-Request-ID"]
    assert body["request_id"] in caplog.text


def test_validation_rejects_bad_email_and_hides_password():
    response = client().post("/api/accounts", json={
        "email": "wrong", "name": "Иван", "password": "short",
    })
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert {field["field"] for field in response.json()["fields"]} == {"body.email", "body.password"}
    assert '"short"' not in response.text


@pytest.mark.integration
def test_login_profile_logout(real_db):
    browser = client()
    assert browser.get("/api/profile").status_code == 401
    account, login = sign_in(browser, "reader")
    cookie = login.headers["set-cookie"]
    for flag in ["HttpOnly", "Secure", "SameSite=strict"]:
        assert flag in cookie
    assert "password" not in account.json()
    response = browser.put("/api/profile", json={"name": "Читатель"})
    assert response.json()["name"] == "Читатель"
    assert browser.get("/api/profile").json()["name"] == "Читатель"
    assert browser.delete("/api/sessions/current").status_code == 204
    assert browser.get("/api/profile").status_code == 401
    with db.connect() as connection:
        assert connection.execute("SELECT count(*) AS total FROM sessions").fetchone()["total"] == 0


@pytest.mark.integration
def test_repeated_registration_and_wrong_credentials(real_db):
    browser = client()
    sign_in(browser, "reader")
    email = "READER@example.com"
    assert browser.post("/api/accounts", json={
        "email": email, "name": "Reader", "password": PASSWORD,
    }).json()["code"] == "email_taken"
    assert browser.post("/api/sessions", json={
        "email": email, "password": "wrong-password",
    }).status_code == 401


@pytest.mark.integration
def test_crud_and_authorization(real_db):
    owner, stranger = client(), client()
    sign_in(owner, "owner")
    sign_in(stranger, "stranger")
    path, book_id = make_book(owner, author="О'Коннор")
    assert stranger.get(path).json()["id"] == book_id
    assert stranger.put(path, json=BOOK).status_code == 403
    assert stranger.delete(path).status_code == 403
    assert client().post("/api/books", json=BOOK).status_code == 401
    assert stranger.get("/api/books", params={"author": "О'Коннор"}).json()[0]["id"] == book_id
    assert stranger.get("/api/books", params={"offset": 1}).json() == []
    assert owner.put(path, json={**BOOK, "copies": 4}).json()["available"] == 4
    assert owner.delete(path).status_code == 204
    assert stranger.get(path).status_code == 404


@pytest.mark.integration
@pytest.mark.parametrize("copies", [0, 101, "2", True])
def test_invalid_book_counts(real_db, copies):
    owner = client()
    sign_in(owner, "owner")
    response = owner.post("/api/books", json={**BOOK, "copies": copies})
    assert response.status_code == 422
    assert response.json()["fields"][0]["field"] == "body.copies"


@pytest.mark.integration
def test_uniqueness_and_rollback(real_db):
    browser = client()
    sign_in(browser, "reader")
    path, book_id = make_book(browser, copies=2)
    duplicate = browser.post("/api/books", json={**BOOK, "title": BOOK["title"].upper()})
    assert duplicate.status_code == 409
    loan = browser.post("/api/loans", json={"book_id": book_id})
    assert loan.status_code == 201
    duplicate = browser.post("/api/loans", json={"book_id": book_id})
    assert duplicate.json()["code"] == "already_borrowed"
    assert browser.get(path).json()["available"] == 1


@pytest.mark.integration
def test_two_readers_and_one_copy(real_db):
    readers = [client(), client()]
    for i, browser in enumerate(readers):
        sign_in(browser, f"reader{i}")
    path, book_id = make_book(readers[0])
    # оба потока ждут здесь, дальше пробуют взять последний экземпляр одновременно
    start = Barrier(2, timeout=10)

    def borrow(browser):
        start.wait()
        return browser.post("/api/loans", json={"book_id": book_id})

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(borrow, readers))
    assert sorted(response.status_code for response in responses) == [201, 409]
    loan = next(response for response in responses if response.status_code == 201)
    winner = responses.index(loan)
    loan_path = loan.headers["Location"]
    assert readers[1 - winner].get(loan_path).status_code == 404
    assert readers[winner].get("/api/loans").json()[0]["title"] == BOOK["title"]
    assert readers[winner].get(path).json()["available"] == 0
    returned = readers[winner].put(f"{loan_path}/return")
    assert returned.json() == readers[winner].put(f"{loan_path}/return").json()
    assert readers[winner].get(path).json()["available"] == 1
    assert readers[0].delete(path).json()["code"] == "book_has_history"
