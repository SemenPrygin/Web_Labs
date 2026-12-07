# Лабы по веб-программированию

Прыгин Семён, 3МО-2.

Первая лаба — отдельный HTTP-сервер. Остальные сделал на одном примере с книгами: можно зарегистрироваться, добавить книгу, взять её и вернуть. Стек — Python, FastAPI, PostgreSQL, Nginx и Docker.

## Как запустить

Открыть Docker Desktop, потом выполнить в папке репозитория:

```powershell
docker buildx version
docker compose up -d --build --wait
```

[Swagger](https://localhost:8443/api/docs) · [OpenAPI](openapi.json). Браузер может предупредить о сертификате, потому что он локальный.

Для первой лабы отдельная команда:

```powershell
docker compose -p web-lab01 -f lab01/compose.yml up -d --build
```

На [localhost:8001](http://localhost:8001/) можно открыть JSON, отправить форму и загрузить файл.

## Что показать в Swagger

1. Зарегистрировать пользователя через `POST /api/accounts` и войти через `POST /api/sessions` с той же почтой и паролем.
2. Создать книгу через `POST /api/books`. Например, `{"title":"Белый клык","author":"Джек Лондон","copies":1}`.
3. В `POST /api/loans` передать `book_id` созданной книги. Первый запрос даст `201`, второй — `409`, потому что свободных экземпляров уже нет.
4. Вернуть книгу через `PUT /api/loans/{loan_id}/return`. В карточке снова будет `available: 1`.

## Лабораторные

1. [HTTP-сервер и Docker](practice/01-http-docker.md)
2. [REST API](practice/02-rest.md)
3. [Валидация и ошибки](practice/03-validation.md)
4. [Слои приложения](practice/04-layers.md)
5. [Тесты](practice/05-tests.md)
6. [Сессии и PostgreSQL](practice/06-sessions-db.md)
7. [Транзакции и индексы](practice/07-queries.md)
8. [Nginx и безопасность](practice/08-nginx.md)
9. [Интеграционные тесты и диагностика](practice/09-diagnostics.md)

## Тесты

```powershell
docker compose build tests
docker compose run --rm tests
```

Прошли все 19 тестов. [Вывод тестов](practice/evidence/tests.txt) · [Скриншоты](practice/screenshots/) · [Вопросы к защите](defense.md).
