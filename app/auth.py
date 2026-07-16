"""Auth utilities."""

from fastapi import Request
from app.database import db
from app.utils.exceptions import UnauthorizedException, ForbiddenException


def get_current_user(request: Request):
    user_id = request.session.get("user_id")
    if not user_id:
        return None
    return db.users.get(user_id)


def require_login(request: Request):
    user = get_current_user(request)
    if not user:
        raise UnauthorizedException("not logged in")
    if user.get("role") == "banned":
        raise ForbiddenException("user is banned")
    return user


def require_admin(request: Request):
    user = require_login(request)
    if user.get("role") != "admin":
        raise ForbiddenException("permission denied")
    return user
