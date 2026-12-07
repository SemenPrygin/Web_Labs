# Лабораторные работы по веб-программированию

Лабораторная № 1 — простой HTTP-сервер. Работы № 2–9 собраны в одном проекте «Каталог книг». В нём есть CRUD, профили читателей, выдача и возврат книг. Работа № 9 дополнительная по плану курса.

## Быстрый запуск

Запустите Docker Desktop и выполните из корня проекта:

```powershell
docker compose version
docker buildx version
docker compose up -d --build --wait
```

Buildx нужен для сборки образов. В Docker Desktop он обычно уже входит в установку. Для отдельной установки Docker Engine проверьте наличие плагинов Compose и Buildx.

- [Swagger для работ 2–9](https://localhost:8443/api/docs) · [Главная страница](https://localhost:8443/) · [Файл OpenAPI](openapi.json)
- HTTP на порту 8080 перенаправляет на HTTPS на порту 8443. Для `localhost` используется самоподписанный сертификат, поэтому браузер может показать предупреждение.
- Сервис `migrate` записывает схему в PostgreSQL и завершает работу со статусом `Exited (0)`. Состояние контейнеров видно в `docker compose ps -a`.

Для [лабораторной № 1](http://localhost:8001/) из того же каталога выполните:

```powershell
docker compose -p web-lab01 -f lab01/compose.yml up -d --build
```

## Быстрая проверка в Swagger

1. Создайте читателя через `POST /api/accounts`. Введите свои учебные `email`, `name` и `password` длиной от 8 символов. Ожидается **201**.
2. Войдите через `POST /api/sessions` с той же почтой и паролем. Ожидается **204**. Браузер запомнит cookie.
3. Создайте книгу через `POST /api/books` с `copies: 1`. Ожидается **201**. Скопируйте `id` из ответа.
4. Дважды вызовите `POST /api/loans`, указав этот ID в `book_id`. Первая выдача вернёт **201**, повторная — **409**. В карточке книги будет `available: 0`.

Для повторной проверки возьмите другой email и другое название книги.

[Снимок ответа 409](practice/screenshots/lab-03-swagger-409.png) · [Вывод проверки Swagger](practice/evidence/swagger-run.txt) · [Полный сценарий](#демонстрация-каталога)

## Проверка HTTP-сервера

На [странице лабораторной № 1](http://localhost:8001/) можно отправить форму и загрузить файл. Команды из корня проекта:

```powershell
curl.exe -i http://localhost:8001/
curl.exe -i http://localhost:8001/api/time
curl.exe -i http://localhost:8001/robots.txt
curl.exe -i http://localhost:8001/missing
curl.exe -i --data "name=Semen" http://localhost:8001/hello
curl.exe -i -F "file=@lab01/requirements.txt" http://localhost:8001/upload
```

Чтобы остановить каталог, выполните `docker compose stop`. Для первого сервера используйте `docker compose -p web-lab01 -f lab01/compose.yml stop`.

## Отчёты и код

| № | Отчёт | Где смотреть код |
|---|---|---|
| 1 | [HTTP-сервер и Docker](practice/01-http-docker.md) | [Первый сервер](lab01/) |
| 2 | [REST API](practice/02-rest.md) | [Маршруты](app/main.py), [OpenAPI](openapi.json) |
| 3 | [Валидация и ошибки](practice/03-validation.md) | [Модели](app/models.py), [обработчики](app/main.py) |
| 4 | [Слои приложения](practice/04-layers.md) | [Сервис](app/service.py), [репозиторий](app/repository.py), [настройки](app/config.py) |
| 5 | [Автоматические тесты](practice/05-tests.md) | [Тесты](tests/) |
| 6 | [Сессии и PostgreSQL](practice/06-sessions-db.md) | [Безопасность](app/security.py), [миграции](migrations/) |
| 7 | [Транзакции и индексы](practice/07-queries.md) | [Операции PostgreSQL](app/repository.py), [EXPLAIN](demo/explain.sql), [N+1](demo/nplus1.py) |
| 8 | [Nginx и безопасность](practice/08-nginx.md) | [Nginx](nginx/), [проверка прав](app/repository.py) |
| 9 | [Интеграционные тесты и диагностика](practice/09-diagnostics.md) | [Тесты API](tests/test_api.py), [тестовое окружение](compose.yml) |

## Демонстрация каталога

Из корня проекта скопируйте публичный сертификат из контейнера и запустите демо-скрипт. Он создаст учебного читателя и проверит CRUD книг, выдачу и возврат.

```powershell
docker compose cp nginx:/etc/nginx/tls/cert.pem demo-cert.pem
python -X utf8 demo/run.py --ca demo-cert.pem
```

В Swagger этот же сценарий можно пройти вручную:

1. Создайте аккаунт через `POST /api/accounts`. Пример тела приведён ниже. Передайте те же `email` и `password` в `POST /api/sessions`. Swagger использует cookie этого браузера автоматически.
2. Отправьте `POST /api/books` с полями `title`, `author`, `copies`. Посмотрите статус 201, заголовок `Location` и `id`.
3. Откройте `GET /api/books/{book_id}`. Проверьте обновление через `PUT`. Удаление через `DELETE` покажите на книге без выдач.
4. В `POST /api/loans` передайте `{"book_id": 1}` с фактическим ID книги. Если экземпляр был последним, второй запрос получает 409. В `GET /api/loans` появится история с названием книги.
5. Верните книгу через `PUT /api/loans/{loan_id}/return`, взяв `id` из ответа выдачи. Повторный возврат оставляет исходное время возврата и то же количество экземпляров.

```json
{"email":"reader@example.com","name":"Читатель","password":"library-demo-password"}
```

```json
{"title":"Капитанская дочка","author":"А. Пушкин","copies":1}
```

### Тесты, запросы и журналы

```powershell
docker compose build tests
docker compose run --rm tests
Get-Content demo/explain.sql -Raw | docker compose exec -T db psql -v ON_ERROR_STOP=1 -U library -d library
docker compose logs api nginx
```

Тесты работают с отдельной базой `library_test`. Скрипт EXPLAIN создаёт временную таблицу на 20 000 строк и откатывает её после сравнения.

При ошибке возьмите `X-Request-ID` из ответа API и найдите его в журнале:

```powershell
docker compose logs api nginx | Select-String "ЗНАЧЕНИЕ_X_REQUEST_ID"
```

### Настройки

Значения по умолчанию рассчитаны на запуск на своём компьютере. Список настроек есть в [.env.example](.env.example). Для установки на сервер задайте свой `DB_PASSWORD`, разрешённые источники `CORS_ORIGINS`, имя хоста и адрес перенаправления. Перед первым запуском подключите доверенный сертификат и ключ к путям, указанным в конфигурации Nginx.

### Материалы

- [Результаты проверки](demo/results.md)
- [Скриншоты](practice/screenshots/) и [вывод команд](practice/evidence/)
- [Контрольные вопросы и ответы](defense.md)
- [План преподавателя](https://github.com/lexforfree/web_prog/blob/main/lab_plan.md)
