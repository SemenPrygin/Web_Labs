import logging
from time import perf_counter
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, FastAPI, Path, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyCookie
from pydantic import BaseModel
from starlette.exceptions import HTTPException

from .config import COOKIE_SECURE, CORS_ORIGINS, SESSION_SECONDS
from .errors import RuleError
from .models import (
    AccountInput, Book, BookInput, Loan, LoanInput, LoanWithTitle, Profile,
    ProfileInput, Register,
)
from .repository import Accounts, Library
from .service import AccountService, BookService


logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
logger = logging.getLogger("library")
logger.setLevel(logging.INFO)
cookie_name = "library_session"
get_token = APIKeyCookie(name=cookie_name, auto_error=False)


class ErrorResponse(BaseModel):
    code: str
    message: str
    request_id: str
    fields: list[dict] | None = None


# у маршрутов каталога префикс /api, nginx передает его целиком
app = FastAPI(title="Каталог книг", docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None)
router = APIRouter(prefix="/api", responses={
    422: {"model": ErrorResponse}, 500: {"model": ErrorResponse},
})


def error_response(request, status, code, message, fields=None, headers=None):
    data = {"code": code, "message": message, "request_id": request.state.request_id}
    if fields is not None:
        data["fields"] = fields
    return JSONResponse(data, status_code=status, headers=headers)


@app.middleware("http")
async def log_request(request: Request, call_next):
    # один id на запрос, потом по нему можно найти строку в логах
    request_id = uuid4().hex
    request.state.request_id = request_id
    start = perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        # подробности остаются в логе, клиенту обычное сообщение
        logger.exception("request_id=%s internal_error", request_id)
        response = error_response(request, 500, "internal_error", "Ошибка сервера")
    response.headers["X-Request-ID"] = request_id
    logger.info(
        "request_id=%s %s %s status=%s ms=%.1f", request_id, request.method,
        request.url.path, response.status_code, (perf_counter() - start) * 1000,
    )
    return response


app.add_middleware(
    CORSMiddleware, allow_origins=CORS_ORIGINS, allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"], allow_headers=["Content-Type"],
    expose_headers=["X-Request-ID", "Location"],
)


@app.exception_handler(RuleError)
async def rule_error(request, error):
    return error_response(request, error.status, error.code, str(error))


@app.exception_handler(HTTPException)
async def http_error(request, error):
    status_text = {404: "Маршрут не найден", 405: "Метод не поддерживается"}
    return error_response(
        request, error.status_code, f"http_{error.status_code}",
        status_text.get(error.status_code, "Ошибка HTTP"), headers=error.headers,
    )


@app.exception_handler(RequestValidationError)
async def validation_error(request, error):
    # из ошибок берем имена полей и подсказки, сами значения не нужны
    fields = [
        {"field": ".".join(map(str, item["loc"])), "message": item["msg"]}
        for item in error.errors()
    ]
    return error_response(request, 422, "validation_error", "Проверьте поля запроса", fields)


def get_accounts():
    return AccountService(Accounts())


def get_library():
    return Library()


def get_books(repository=Depends(get_library)):
    return BookService(repository)


def current_user(token=Depends(get_token), accounts=Depends(get_accounts)):
    # профиль ищем по токену из cookie
    return accounts.profile(token)


ID = Annotated[int, Path(ge=1, le=2147483647)]
User = Annotated[dict, Depends(current_user)]
Books = Annotated[BookService, Depends(get_books)]
Account = Annotated[AccountService, Depends(get_accounts)]
Repo = Annotated[Library, Depends(get_library)]
AuthErrors = {401: {"model": ErrorResponse}}
BookErrors = {
    **AuthErrors, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse},
    409: {"model": ErrorResponse},
}


@router.get("/health", tags=["Сервер"])
def health():
    return {"ok": True}


@router.post("/accounts", status_code=201, response_model=Profile, tags=["Аккаунт"],
             responses={409: {"model": ErrorResponse}})
def register(data: Register, accounts: Account):
    return accounts.register(data)


@router.post("/sessions", status_code=204, tags=["Аккаунт"], responses=AuthErrors)
def login(data: AccountInput, accounts: Account, request: Request):
    # старая cookie нужна только если пользователь входит еще раз
    token = accounts.login(data, request.cookies.get(cookie_name))
    response = Response(status_code=204)
    # браузер сам пришлет эту cookie в следующих запросах
    response.set_cookie(
        cookie_name, token, max_age=SESSION_SECONDS, httponly=True,
        secure=COOKIE_SECURE, samesite="strict",
    )
    return response


@router.delete("/sessions/current", status_code=204, tags=["Аккаунт"])
def logout(accounts: Account, request: Request):
    accounts.logout(request.cookies.get(cookie_name))
    response = Response(status_code=204)
    response.delete_cookie(cookie_name, httponly=True, secure=COOKIE_SECURE, samesite="strict")
    return response


@router.get("/profile", response_model=Profile, tags=["Аккаунт"], responses=AuthErrors)
def profile(user: User):
    return user


@router.put("/profile", response_model=Profile, tags=["Аккаунт"], responses=AuthErrors)
def update_profile(data: ProfileInput, user: User, accounts: Account):
    return accounts.update_profile(user["id"], data.name)


@router.get("/books", response_model=list[Book], tags=["Книги"])
def list_books(books: Books, author: str = Query("", max_length=80),
               offset: int = Query(0, ge=0, le=2147483647), limit: int = Query(20, ge=1, le=100)):
    return books.list_books(author.strip(), offset, limit)


@router.get("/books/{book_id}", response_model=Book, tags=["Книги"],
            responses={404: {"model": ErrorResponse}})
def get_book(book_id: ID, books: Books):
    return books.get_book(book_id)


@router.post("/books", response_model=Book, status_code=201, tags=["Книги"],
             responses={**AuthErrors, 409: {"model": ErrorResponse}})
def create_book(data: BookInput, response: Response, user: User, books: Books):
    book = books.create_book(user["id"], data)
    response.headers["Location"] = f"/api/books/{book['id']}"  # адрес новой книги
    return book


@router.put("/books/{book_id}", response_model=Book, tags=["Книги"], responses=BookErrors)
def update_book(book_id: ID, data: BookInput, user: User, books: Books):
    return books.update_book(book_id, user["id"], data)


@router.delete("/books/{book_id}", status_code=204, tags=["Книги"], responses=BookErrors)
def delete_book(book_id: ID, user: User, books: Books):
    books.delete_book(book_id, user["id"])
    return Response(status_code=204)


@router.get("/loans", response_model=list[LoanWithTitle], tags=["Выдачи"], responses=AuthErrors)
def list_loans(user: User, repository: Repo, limit: int = Query(20, ge=1, le=100)):
    return repository.list_loans(user["id"], limit)


@router.get("/loans/{loan_id}", response_model=Loan, tags=["Выдачи"],
            responses={**AuthErrors, 404: {"model": ErrorResponse}})
def get_loan(loan_id: ID, user: User, repository: Repo):
    return repository.get_loan(user["id"], loan_id)


@router.post("/loans", status_code=201, response_model=Loan, tags=["Выдачи"],
             responses={**AuthErrors, 404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}})
def borrow(data: LoanInput, user: User, books: Books, response: Response):
    loan = books.borrow(user["id"], data.book_id)
    response.headers["Location"] = f"/api/loans/{loan['id']}"
    return loan


@router.put("/loans/{loan_id}/return", response_model=Loan, tags=["Выдачи"],
            responses={**AuthErrors, 404: {"model": ErrorResponse}})
def return_book(loan_id: ID, user: User, books: Books):
    return books.return_book(user["id"], loan_id)


app.include_router(router)
