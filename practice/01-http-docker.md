# Лабораторная № 1. HTTP-сервер и Docker

Результат — небольшой сервер на FastAPI. В нём есть HTML, JSON, обычный текст, форма и загрузка файла. Приложение слушает порт 8000 внутри контейнера, браузер обращается к порту 8001 на хосте. [Код](../lab01/main.py) · [Compose](../lab01/compose.yml) · [Снимок страницы](screenshots/lab-01-http.png) · [Результаты](../demo/results.md)

## Занятие 1

1. **Разбор запроса.** `POST /api/users` передаёт серверу данные нового пользователя. `Host` задаёт адрес, `Content-Type` — формат тела, `Content-Length` — длину тела в байтах, `Authorization` — данные для проверки доступа. В теле JSON с именем, email и возрастом. Длину для реального запроса считает клиент.
2. **Статусы.** Список — 200, создание — 201, неизвестный ID — 404, ошибка формата email — 400 по вариантам задачи, дубликат — 409, сбой приложения — 500, удаление с пустым телом — 204, требуется вход — 401. В нашем FastAPI проверка полей даёт 422.
3. **Адрес и порты.** При `https://example.com:8080` браузер ищет IP для домена и пытается установить TLS на порту 8080. Обычные порты HTTP и HTTPS — 80 и 443. `localhost` указывает на свою машину, обычно это `127.0.0.1` или `::1`. Кэш DNS хранит результаты запросов некоторое время и уменьшает число повторных обращений.
4. **Путь запроса.** Браузер → Nginx → FastAPI → драйвер PostgreSQL → база. Nginx принимает HTTPS, FastAPI выбирает маршрут, драйвер передаёт SQL и возвращает строки. Для первого сервера достаточно браузера и FastAPI.
5. **Content-Type.** HTML — `text/html`, JSON — `application/json`, XML — `application/xml`, PNG — `image/png`, форма с файлом — `multipart/form-data`, CSS — `text/css`, JavaScript — `text/javascript`.
6. **HTTP через curl.** При `curl -v` строки с `>` относятся к запросу, с `<` — к строке статуса и заголовкам ответа. Следом видно тело. 404 показывает отсутствие ресурса, 500 — серверную ошибку. [Замеры публичного HTTP](evidence/public-http.txt)
7. **Простой сервер.** `docker compose up -d --build` из `lab01` запускает сервер на [localhost:8001](http://localhost:8001/). Главная страница задана в обработчике `home`. Для встроенного сервера с файлом `index.html` команда из его папки — `python -m http.server 8000`. Порт 80 может быть занят, а на некоторых системах для него нужны дополнительные права.
8. **Анализ сайта.** Главная страница JSONPlaceholder вернула 200, `text/html; charset=UTF-8`, 74 777 байт и `Cache-Control: public, max-age=43200`. Для JSON взял `GET /posts/1` у того же сайта. Во вкладке Network статус и заголовки видны в Headers, время — в Timing. [Результаты HTTP](evidence/public-http.txt)

## Занятие 2

1. **Конфигурация из задачи.** Сервер слушает 8080, TLS включён. Пул от 5 до 20 подключений. Включены аутентификация, логирование и кэширование. TTL — 3600 секунд.
2. **Compose из задачи.** Сервисы `web`, `app`, `db`, `redis`. Хост открывает `web` через 8080. Приложению передаются `DATABASE_URL` и `REDIS_URL`. Данные PostgreSQL лежат в `pgdata`. В Nginx подключаются папка HTML и конфиг только для чтения. `depends_on` задаёт порядок запуска. Готовность БД проверяется отдельно через healthcheck.
3. **Мой пример YAML для параметров задания.**

```yaml
server:
  port: 3000
database:
  host: db
  port: 5432
  max_connections: 100
redis:
  host: redis
  port: 6379
logging:
  file: /var/log/app.log
authentication:
  enabled: true
```

4. **Compose для каталога.** API собирается из [Dockerfile](../Dockerfile). PostgreSQL запускается из готового образа. Nginx публикует HTTP и HTTPS. Драйвер получает параметры PostgreSQL через `PGHOST`, `PGDATABASE`, `PGUSER` и `PGPASSWORD`. Логи читаю через `docker compose logs`. [Основной Compose](../compose.yml)
5. **Dockerfile.** `FROM` выбирает версию Python, `WORKDIR` задаёт директорию, `COPY` переносит зависимости и код, `RUN` ставит зависимости, `CMD` запускает сервер. Файл зависимостей копируется отдельно, чтобы изменение `main.py` само по себе не сбрасывало слой установки. [Dockerfile сервера](../lab01/Dockerfile)
6. **Контейнер.** `docker version` показывает клиент и движок, `docker ps` — запущенные контейнеры, `docker logs` — их вывод. Проверку Nginx провёл в составе каталога на порту 8080.
7. **Команды Compose.** `up -d --build` собирает и запускает, `ps -a` показывает статус, `logs api` показывает журнал приложения, `stop` останавливает контейнеры. `up -d --force-recreate` пересоздаёт их с текущей конфигурацией.
8. **Диагностика.** Проверяю `ps -a` и журнал, затем рабочую папку и процесс через `exec`. Проверяю, что адрес БД равен имени её сервиса, что API слушает нужный порт и что `pg_isready` отвечает. Пароли в вывод не включаю.
9. **Хранение.** В bind mount указывают путь на хосте. Именованным томом управляет Docker. При обычном `down` именованные тома сохраняются. `docker volume ls` показывает список. В проекте PostgreSQL использует `db_data`, Nginx — `tls_data`.
10. **Сеть.** Compose автоматически даёт DNS-имена сервисам. Nginx ходит к `api:8000`, API — к `db:5432`. С хоста проверяю маршрут `/api/health`, из контейнера Nginx можно обратиться к `http://api:8000/api/health`. Сеть можно найти через `docker network ls` и открыть через `docker network inspect`. [Журнал Docker и HTTP](evidence/local-checks.txt)

[Занятие 1](https://github.com/lexforfree/web_prog/blob/main/materials/pract_01/practice/tasks.md) · [Занятие 2](https://github.com/lexforfree/web_prog/blob/main/materials/pract_02/practice/tasks.md)
