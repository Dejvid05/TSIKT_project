"""Spustenie: python -m uvicorn server.api:app --reload (jeden worker)."""
from contextlib import asynccontextmanager
import logging
import os
from pathlib import Path
from typing import Annotated
from uuid import UUID

import duckdb
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, UploadFile
from datetime import date as Date
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from server import auth, ucty, transakcie, import_csv, analytika
from server.opravnenia import require_account
from server.db import Database
from server import modely as m

bearer = HTTPBearer(auto_error=False)


def get_db(request: Request):
    return request.app.state.db


def session_token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(401, "Vyžaduje sa prihlásenie.", headers={"WWW-Authenticate": "Bearer"})
    return credentials.credentials


def get_user(db=Depends(get_db), token=Depends(session_token)):
    return auth.current_user(db, token)


def create_app(db_path: str | Path | None = None) -> FastAPI:
    path = db_path or os.environ.get("DB_PATH") or Path(__file__).resolve().parents[1] / "runtime" / "bank.duckdb"

    @asynccontextmanager
    async def lifespan(application):
        application.state.db = Database(path)
        application.state.db.initialize()
        yield

    app = FastAPI(title="Moje financie", version="1.0.0", lifespan=lifespan)

    @app.exception_handler(duckdb.Error)
    async def database_error(request, exc):
        logging.getLogger(__name__).exception("Databázová operácia zlyhala", exc_info=exc)
        return JSONResponse(status_code=500, content={"detail": "Uloženie dát zlyhalo. Skúste operáciu zopakovať."})

    @app.post("/auth/register", response_model=m.UserResponse, status_code=201, tags=["Prihlásenie"])
    def register(data: m.Register, db=Depends(get_db)):
        return auth.register(db, data)

    @app.post("/auth/login", response_model=m.TokenResponse, tags=["Prihlásenie"])
    def login(data: m.Login, db=Depends(get_db)):
        return auth.login(db, data)

    @app.get("/auth/me", response_model=m.UserResponse, tags=["Prihlásenie"])
    def me(user=Depends(get_user)):
        return user

    @app.post("/auth/logout", status_code=204, tags=["Prihlásenie"])
    def logout(user=Depends(get_user), token=Depends(session_token), db=Depends(get_db)):
        auth.logout(db, token)
        return Response(status_code=204)

    @app.get("/accounts", response_model=list[m.AccountResponse], tags=["Účty"])
    def accounts(user=Depends(get_user), db=Depends(get_db)):
        return ucty.list_accounts(db, user["id"])

    @app.post("/accounts", response_model=m.AccountResponse, status_code=201, tags=["Účty"])
    def create_account(data: m.AccountCreate, user=Depends(get_user), db=Depends(get_db)):
        return ucty.create_account(db, user["id"], data)

    @app.get("/accounts/{account_id}", response_model=m.AccountResponse, tags=["Účty"])
    def account(account_id: UUID, user=Depends(get_user), db=Depends(get_db)):
        return ucty.get_account(db, user["id"], account_id)

    @app.put("/accounts/{account_id}", response_model=m.AccountResponse, tags=["Účty"])
    def update_account(account_id: UUID, data: m.AccountUpdate, user=Depends(get_user), db=Depends(get_db)):
        return ucty.update_account(db, user["id"], account_id, data)

    @app.get("/accounts/{account_id}/members", response_model=list[m.MemberResponse], tags=["Zdieľanie"])
    def members(account_id: UUID, user=Depends(get_user), db=Depends(get_db)):
        return ucty.list_members(db, user["id"], account_id)

    @app.post("/accounts/{account_id}/members", response_model=m.MemberResponse, status_code=201, tags=["Zdieľanie"])
    def add_member(account_id: UUID, data: m.MemberCreate, user=Depends(get_user), db=Depends(get_db)):
        return ucty.add_member(db, user["id"], account_id, data)

    @app.delete("/accounts/{account_id}/members/{member_id}", status_code=204, tags=["Zdieľanie"])
    def remove_member(account_id: UUID, member_id: UUID, user=Depends(get_user), db=Depends(get_db)):
        ucty.remove_member(db, user["id"], account_id, member_id)
        return Response(status_code=204)

    @app.get("/categories", response_model=list[m.CategoryResponse], tags=["Kategórie"])
    def categories(user=Depends(get_user), db=Depends(get_db)):
        return ucty.list_categories(db)

    @app.get("/accounts/{account_id}/transactions", response_model=m.TransactionList, tags=["Transakcie"])
    def transactions(account_id: UUID, date_from: Date | None = None, date_to: Date | None = None,
                     category_id: UUID | None = None, kind: m.Kind | None = None,
                     q: str | None = Query(default=None, max_length=200),
                     limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0),
                     user=Depends(get_user), db=Depends(get_db)):
        return transakcie.list_transactions(db, user["id"], account_id, date_from=date_from,
                                            date_to=date_to, category_id=category_id, kind=kind,
                                            q=q, limit=limit, offset=offset)

    @app.post("/accounts/{account_id}/transactions", response_model=m.TransactionResponse, status_code=201, tags=["Transakcie"])
    def create_transaction(account_id: UUID, data: m.TransactionCreate, user=Depends(get_user), db=Depends(get_db)):
        return transakcie.create_transaction(db, user["id"], account_id, data)

    @app.get("/accounts/{account_id}/transactions/{transaction_id}", response_model=m.TransactionResponse, tags=["Transakcie"])
    def transaction(account_id: UUID, transaction_id: UUID, user=Depends(get_user), db=Depends(get_db)):
        return transakcie.get_transaction(db, user["id"], account_id, transaction_id)

    @app.put("/accounts/{account_id}/transactions/{transaction_id}", response_model=m.TransactionResponse, tags=["Transakcie"])
    def update_transaction(account_id: UUID, transaction_id: UUID, data: m.TransactionUpdate, user=Depends(get_user), db=Depends(get_db)):
        return transakcie.update_transaction(db, user["id"], account_id, transaction_id, data)

    @app.delete("/accounts/{account_id}/transactions/{transaction_id}", status_code=204, tags=["Transakcie"])
    def delete_transaction(account_id: UUID, transaction_id: UUID, user=Depends(get_user), db=Depends(get_db)):
        transakcie.delete_transaction(db, user["id"], account_id, transaction_id)
        return Response(status_code=204)

    @app.post("/accounts/{account_id}/import/csv", response_model=m.ImportResult, tags=["Import"])
    def import_file(account_id: UUID, file: UploadFile, user=Depends(get_user), db=Depends(get_db)):
        with db.connection() as con:
            require_account(con, user["id"], account_id, admin=True)
        raw = file.file.read(import_csv.MAX_BYTES + 1)
        return import_csv.import_transactions(db, user["id"], account_id, raw)

    @app.get("/accounts/{account_id}/analytics", response_model=m.AnalyticsResponse, tags=["Analytika"])
    def analytics(account_id: UUID, date_from: Date | None = None, date_to: Date | None = None,
                  user=Depends(get_user), db=Depends(get_db)):
        return analytika.analytics(db, user["id"], account_id, date_from, date_to)

    return app


app = create_app()
