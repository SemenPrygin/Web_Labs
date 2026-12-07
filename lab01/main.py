from datetime import datetime, timezone

from fastapi import FastAPI, Form, UploadFile
from fastapi.responses import HTMLResponse, PlainTextResponse

app = FastAPI(title="Лабораторная 1")


# тут обычная html-страница, с нее можно дернуть разные запросы
@app.get("/", response_class=HTMLResponse)
def home():
    return """<!doctype html>
<html lang="ru">
<head><meta charset="utf-8"><title>Лабораторная 1</title></head>
<body>
    <h1>Первый HTTP-сервер</h1>
    <ul>
        <li><a href="/api/time">Время в JSON</a></li>
        <li><a href="/robots.txt">Обычный текст</a></li>
        <li><a href="/missing">Страница с ответом 404</a></li>
        <li><a href="/docs">Swagger</a></li>
    </ul>
    <form action="/hello" method="post">
        <label>Имя <input name="name" required></label>
        <button>Отправить</button>
    </form>
    <form action="/upload" method="post" enctype="multipart/form-data">
        <label>Файл <input type="file" name="file" required></label>
        <button>Загрузить</button>
    </form>
</body>
</html>"""


@app.get("/api/time")
def time():
    return {"utc": datetime.now(timezone.utc).isoformat()}  # словарь FastAPI сам отдаст как JSON


@app.get("/robots.txt", response_class=PlainTextResponse)
def robots():
    return "User-agent: *\nDisallow:\n"


@app.post("/hello")
def hello(name: str = Form(max_length=80)):
    # имя берем из формы
    return {"message": f"Привет, {name}!"}


@app.post("/upload")
async def upload(file: UploadFile):
    # показываем только имя, тип и размер того что пришло
    return {"filename": file.filename, "content_type": file.content_type, "size": file.size}
