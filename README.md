# Лабораторные работы по веб-программированию

Прыгин Семён, 3МО-2.

Лаба 1 - простой HTTP-сервер. Лабы 2–9 - каталог книг на FastAPI с PostgreSQL.

## Запуск

Открыть Docker Desktop. Команды запуска выполняются из корня репозитория.

```powershell
# Проверить, что Buildx установлен
docker buildx version

# Лаба 1
docker compose -p web-lab01 -f lab01/compose.yml up -d --build

# Каталог книг, лабы 2–9
docker compose up -d --build --wait
```

[Первая лаба](http://localhost:8001/) · [Swagger каталога](https://localhost:8443/api/docs) · [OpenAPI](openapi.json)

Для HTTPS используется локальный самоподписанный сертификат.

## Работы

1. [HTTP-сервер и Docker](practice/01-http-docker.md)
2. [REST API](practice/02-rest.md)
3. [Валидация и ошибки](practice/03-validation.md)
4. [Слои приложения](practice/04-layers.md)
5. [Тесты API](practice/05-tests.md)
6. [Сессии и PostgreSQL](practice/06-sessions-db.md)
7. [Транзакции и индексы](practice/07-queries.md)
8. [Nginx и безопасность](practice/08-nginx.md)
9. [Интеграционные тесты и диагностика](practice/09-diagnostics.md)
