import argparse
import json
import ssl
from http.cookiejar import CookieJar
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, HTTPSHandler, Request, build_opener
from uuid import uuid4


def main():
    parser = argparse.ArgumentParser(description="Демо каталога книг")
    parser.add_argument("--ca", required=True, help="Сертификат локального Nginx")
    parser.add_argument("--base", default="https://127.0.0.1:8443", help="Адрес каталога")
    args = parser.parse_args()
    ssl_context = ssl.create_default_context(cafile=args.ca)
    browser = build_opener(HTTPSHandler(context=ssl_context), HTTPCookieProcessor(CookieJar()))
    base = args.base.rstrip("/")

    def request(method, path, status, data=None):
        body = json.dumps(data).encode() if data is not None else None
        headers = {"Content-Type": "application/json"} if body is not None else {}
        req = Request(base + path, data=body, headers=headers, method=method)
        try:
            response = browser.open(req, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            body = response.read()
            print(f"{method} {path} → {response.status}")
            if response.status != status:
                raise RuntimeError(body.decode())
            return (json.loads(body) if body else {}), response.headers

    suffix = uuid4().hex[:8]  # для повторного запуска берем новую почту и название книги
    account = {"email": f"demo-{suffix}@example.com", "password": "demo-library-2026"}
    request("GET", "/api/profile", 401)
    request("POST", "/api/accounts", 201, {**account, "name": "Читатель"})
    request("POST", "/api/sessions", 204, account)
    request("PUT", "/api/profile", 200, {"name": "Читатель библиотеки"})

    data = {"title": f"Книга {suffix}", "author": "Демо автор", "copies": 1}
    request("POST", "/api/books", 422, {**data, "copies": 0})
    book, headers = request("POST", "/api/books", 201, data)
    book_path = headers["Location"]
    request("GET", book_path, 200)
    request("PUT", book_path, 200, {**data, "author": "Автор для защиты"})
    _, headers = request("POST", "/api/loans", 201, {"book_id": book["id"]})
    loan_path = headers["Location"]
    book, _ = request("GET", book_path, 200)
    assert book["available"] == 0
    request("POST", "/api/loans", 409, {"book_id": book["id"]})
    request("GET", "/api/loans", 200)

    request("PUT", loan_path + "/return", 200)
    request("PUT", loan_path + "/return", 200)
    book, _ = request("GET", book_path, 200)
    assert book["available"] == 1
    _, headers = request("POST", "/api/books", 201, {**data, "title": f"Черновик {suffix}"})
    request("DELETE", headers["Location"], 204)
    request("GET", headers["Location"], 404)
    request("DELETE", "/api/sessions/current", 204)
    request("GET", "/api/profile", 401)


if __name__ == "__main__":
    main()
