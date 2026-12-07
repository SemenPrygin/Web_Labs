# Лаба 1. HTTP-сервер и Docker

Сервер написан на Python и FastAPI. В [Dockerfile](../lab01/Dockerfile) заданы зависимости и команда запуска. В [Compose](../lab01/compose.yml) порт контейнера 8000 проброшен на порт 8001 компьютера.

```powershell
docker compose -p web-lab01 -f lab01/compose.yml up -d --build
curl.exe -i http://localhost:8001/
curl.exe -i http://localhost:8001/api/time
curl.exe -i http://localhost:8001/missing
```

По `/` сервер отдаёт HTML, по `/api/time` — JSON. Для неизвестного адреса возвращает 404. Метод и путь указывают, что запросил клиент. `Content-Type` в ответе показывает формат тела.

[Код](../lab01/main.py) · [Скриншот страницы](screenshots/lab-01-http.png) · [Вывод команд](evidence/local-checks.txt)
