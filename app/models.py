from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints


Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
Password = Annotated[str, StringConstraints(min_length=8, max_length=128)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")  # лишние поля в запросе считаем ошибкой


class BookInput(Input):
    title: Title
    author: Name
    copies: int = Field(strict=True, ge=1, le=100)  # ждем целое число, строка "2" не подойдет


class Book(BookInput):
    id: int
    owner_id: int
    available: int


class AccountInput(Input):
    email: EmailStr
    password: Password


class ProfileInput(Input):
    name: Name


class Register(AccountInput, ProfileInput):
    # для регистрации нужны и почта с паролем, и имя
    pass


class Profile(BaseModel):
    id: int
    email: EmailStr
    name: str


class LoanInput(Input):
    book_id: int = Field(strict=True, gt=0, le=2147483647)


class Loan(BaseModel):
    id: int
    book_id: int
    borrowed_at: datetime
    returned_at: datetime | None


class LoanWithTitle(Loan):
    title: str
