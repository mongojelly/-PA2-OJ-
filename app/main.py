"""FastAPI application entry point."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.sessions import SessionMiddleware
from app.config import SESSION_SECRET_KEY
from app.database import db
from app.utils.exceptions import AppException

from app.routers import problems, submissions, languages, auth, users, logs, admin, advance

app = FastAPI(
    title="Simple OJ System - Student Template",
    description="A simple online judge system for programming assignments",
    version="1.0.0",
)

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET_KEY,
    max_age=3600,
    session_cookie="my_session",
)

app.include_router(problems.router)
app.include_router(submissions.router)
app.include_router(languages.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(logs.router)
app.include_router(admin.router)
app.include_router(advance.router)


@app.exception_handler(AppException)
async def global_exception_handler(request: Request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.code, "msg": exc.msg, "data": None},
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"code": 500, "msg": "internal server error", "data": None},
    )

@app.get("/")
async def welcome():
    return "Welcome!"