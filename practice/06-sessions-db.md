# Лаба 6. Сессии и PostgreSQL

При регистрации пароль хешируется с солью. После входа сервер выдаёт cookie. В PostgreSQL хранится хеш токена сессии, ID аккаунта и срок действия. Так сервер узнаёт, чей профиль показывать в следующем запросе.

В Swagger проверка начинается с регистрации.

1. `POST /api/accounts` — регистрация с полями `email`, `name`, `password`.
2. `POST /api/sessions` — вход с теми же `email` и `password`.
3. `GET /api/profile` и `PUT /api/profile` — просмотр и изменение имени.
4. `DELETE /api/sessions/current` — выход. После него профиль возвращает 401.

Книги, выдачи и аккаунты лежат в PostgreSQL. Значения передаются драйверу параметрами `%s`. При запуске Docker Compose применяет [миграции](../migrations/).

[Доступ к БД](../app/repository.py) · [Вывод проверки](evidence/catalog-run.txt)
