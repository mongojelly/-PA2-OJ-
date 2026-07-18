"""Step 4: Auth routes."""

from fastapi import APIRouter, Request
from app.database import db
from app.schemas.models import LoginRequest
from app.utils.security import verify_password
from app.utils.exceptions import UnauthorizedException, BadRequestException, ForbiddenException

router = APIRouter(tags=["auth"])


@router.post("/api/auth/login")
async def login(request: Request, data: LoginRequest):
    if not data.username or not data.password:
        raise BadRequestException("username and password are required")
    user = None
    for u in db.users.values():
        if u["username"] == data.username:
            user = u
            break
    if not user:
        raise UnauthorizedException("username or password incorrect")
    if not verify_password(data.password, user["password"]):
        raise UnauthorizedException("username or password incorrect")
    if user.get("role") == "banned":
        raise ForbiddenException("user is banned")
    request.session["user_id"] = user["user_id"]
    return {"code": 200, "msg": "login success",
            "data": {"user_id": user["user_id"], "username": user["username"], "role": user["role"]}}


@router.post("/api/auth/logout")
async def logout(request: Request):
    user_id = request.session.get("user_id")
    if not user_id:
        raise UnauthorizedException("not logged in")
    request.session.clear()
    return {"code": 200, "msg": "logout success", "data": None}
