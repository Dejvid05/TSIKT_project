"""Verejný kontrakt API. Peňažné hodnoty sa v JSON serializujú ako reťazce."""
from datetime import date as Date, datetime
from decimal import Decimal
import re
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

Money = Annotated[Decimal, Field(max_digits=14, decimal_places=2, allow_inf_nan=False)]
Kind = Literal["income", "expense", "investment"]
Role = Literal["admin", "member"]


def normalize_email(value: str) -> str:
    value = value.strip().lower()
    if len(value) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
        raise ValueError("Zadajte platný e-mail.")
    return value


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Register(InputModel):
    name: str = Field(min_length=1, max_length=100)
    email: str
    password: str = Field(min_length=8)

    _email = field_validator("email")(normalize_email)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        if not value.strip():
            raise ValueError("Meno nesmie byť prázdne.")
        return value.strip()

    @field_validator("password")
    @classmethod
    def password_bytes(cls, value):
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Heslo môže mať najviac 72 bajtov v UTF-8.")
        return value


class Login(InputModel):
    email: str
    password: str = Field(min_length=1, max_length=1000)

    _email = field_validator("email")(normalize_email)


class UserResponse(BaseModel):
    id: UUID
    email: str
    name: str
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_at: datetime
    user: UserResponse


class AccountCreate(InputModel):
    name: str = Field(min_length=1, max_length=100)
    opening_balance: Money = Decimal("0.00")

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        if not value.strip():
            raise ValueError("Názov nesmie byť prázdny.")
        return value.strip()


class AccountUpdate(AccountCreate):
    opening_balance: Money


class AccountResponse(BaseModel):
    id: UUID
    name: str
    currency: str
    opening_balance: Decimal
    created_at: datetime
    role: Role


class MemberCreate(InputModel):
    email: str
    _email = field_validator("email")(normalize_email)


class MemberResponse(BaseModel):
    user_id: UUID
    email: str
    name: str
    role: Role


class CategoryResponse(BaseModel):
    id: UUID
    code: str
    name: str
    kind: Kind


class TransactionCreate(InputModel):
    date: Date
    amount: Money
    category_id: UUID
    description: str = Field(default="", max_length=500)
    external_id: str | None = Field(default=None, max_length=100)

    @field_validator("date", mode="before")
    @classmethod
    def iso_date_only(cls, value):
        if type(value) is Date:
            return value
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("Dátum musí mať formát YYYY-MM-DD.")
        return value

    @field_validator("amount")
    @classmethod
    def nonzero(cls, value):
        if value == 0:
            raise ValueError("Suma nesmie byť nulová.")
        return value

    @field_validator("description")
    @classmethod
    def clean_description(cls, value):
        return value.strip()

    @field_validator("external_id")
    @classmethod
    def clean_reference(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Identifikátor nesmie byť prázdny.")
        return value


class TransactionUpdate(TransactionCreate):
    pass


class TransactionResponse(TransactionCreate):
    id: UUID
    account_id: UUID
    kind: Kind
    category_name: str
    created_by: UUID
    created_at: datetime


class TransactionList(BaseModel):
    items: list[TransactionResponse]
    total: int
    limit: int
    offset: int


class ImportErrorRow(BaseModel):
    row: int
    field: str
    message: str


class ImportResult(BaseModel):
    total_rows: int
    imported: int
    rejected: int
    errors: list[ImportErrorRow]


class Summary(BaseModel):
    income: Decimal
    expenses: Decimal
    invested: Decimal
    remaining: Decimal
    balance_at_end: Decimal


class MonthlyCashflow(BaseModel):
    month: str
    income: Decimal
    expenses: Decimal
    invested: Decimal
    remaining: Decimal


class CategoryTotal(BaseModel):
    category_id: UUID
    category_name: str
    amount: Decimal


class DailyBalance(BaseModel):
    date: Date
    balance: Decimal


class InvestmentMonth(BaseModel):
    month: str
    invested: Decimal
    cumulative_invested: Decimal


class AnalyticsResponse(BaseModel):
    summary: Summary
    monthly_cashflow: list[MonthlyCashflow]
    expenses_by_category: list[CategoryTotal]
    daily_balance: list[DailyBalance]
    investment_history: list[InvestmentMonth]
