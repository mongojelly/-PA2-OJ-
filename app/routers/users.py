"""Step 4: User management routes."""

import uuid
from datetime import datetime
from fastapi import APIRouter, Request
from app.database import db
from app.schemas.models import RegisterRequest, RoleUpdateRequest
from app.utils.security import hash_password
from app.utils.exceptions import BadRequestException, NotFoundException, ForbiddenException
from app.auth import require_login, require_admin

router = APIRouter(tags=["users"])


@router.post("/api/users/")
async def register_user(data: RegisterRequest):
    if not data.username or not data.password:
        raise BadRequestException("username and password are required")
    if len(data.username) < 3 or len(data.username) > 40:
        raise BadRequestException("username must be 3-40 characters")
    if len(data.password) < 6:
        raise BadRequestException("password must be at least 6 characters")
    for u in db.users.values():
        if u["username"] == data.username:
            raise BadRequestException("username already exists")
    now = datetime.now().strftime("%Y-%m-%d")
    uid = str(uuid.uuid4())
    db.users[uid] = {
        "user_id": uid, "username": data.username,
        "password": hash_password(data.password),
        "role": "user", "join_time": now,
        "submit_count": 0, "resolve_count": 0,
    }
    return {"code": 200, "msg": "register success", "data": {
        "user_id": uid, "username": data.username,
        "join_time": now, "role": "user",
        "submit_count": 0, "resolve_count": 0,
    }}


@router.get("/api/users/{user_id}")
async def get_user_info(request: Request, user_id: str):
    user = require_login(request)
    target = db.users.get(user_id)
    if not target:
        raise NotFoundException("user not found")
    if target["user_id"] != user["user_id"] and user["role"] != "admin":
        raise ForbiddenException("permission denied")
    return {"code": 200, "msg": "success", "data": {
        "user_id": target["user_id"], "username": target["username"],
        "join_time": target.get("join_time", ""),
        "role": target.get("role", "user"),
        "submit_count": target.get("submit_count", 0),
        "resolve_count": target.get("resolve_count", 0),
    }}


@router.put("/api/users/{user_id}/role")
async def update_user_role(request: Request, user_id: str, data: RoleUpdateRequest):
    user = require_admin(request)
    target = db.users.get(user_id)
    if not target:
        raise NotFoundException("user not found")
    valid = ["admin", "user", "banned"]
    if data.role not in valid:
        raise BadRequestException(f"invalid role, must be one of {valid}")
    target["role"] = data.role
    return {"code": 200, "msg": "role updated",
            "data": {"user_id": user_id, "role": data.role}}


@router.get("/api/users/")
async def list_users(request: Request, page: int = None, page_size: int = None):
    user = require_admin(request)
    all_users = list(db.users.values())
    total = len(all_users)
    if page is not None:
        if page_size is None:
            raise BadRequestException("page_size is required when page is provided")
        start = (page - 1) * page_size
        all_users = all_users[start:start + page_size]
    elif page_size is not None:
        all_users = all_users[:page_size]
    return {"code": 200, "msg": "success", "data": {
        "total": total,
        "users": [{
            "user_id": u["user_id"], 
            "username": u["username"],
            "role": u.get("role", "user"), 
            "join_time": u.get("join_time", ""),
            "submit_count": u.get("submit_count", 0),
            "resolve_count": u.get("resolve_count", 0),
        } for u in all_users],
    }}


@router.post("/api/users/admin")
async def create_admin(request: Request, data: RegisterRequest):
    user = require_admin(request)
    if not data.username or not data.password:
        raise BadRequestException("username and password are required")
    for u in db.users.values():
        if u["username"] == data.username:
            raise BadRequestException("username already exists")
    now = datetime.now().strftime("%Y-%m-%d")
    uid = str(uuid.uuid4())
    db.users[uid] = {
        "user_id": uid, "username": data.username,
        "password": hash_password(data.password),
        "role": "admin", "join_time": now,
        "submit_count": 0, "resolve_count": 0,
    }
    return {"code": 200, "msg": "success", "data": {"user_id": uid, "username": data.username}}
