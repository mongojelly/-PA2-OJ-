"""Step 5: Log and audit routes."""

from datetime import datetime
from fastapi import APIRouter, Request
from app.database import db
from app.schemas.models import LogVisibilityRequest
from app.utils.exceptions import NotFoundException, ForbiddenException, BadRequestException
from app.auth import require_login, require_admin

router = APIRouter(tags=["logs"])


@router.get("/api/submissions/{submission_id}/log")
async def get_submission_log(request: Request, submission_id: str):
    user = require_login(request)
    sub = db.submissions.get(submission_id)
    if not sub:
        raise NotFoundException("submission not found")

    problem = db.problems.get(sub["problem_id"])
    public_cases = problem.get("public_cases", False) if problem else False
    is_owner = sub["user_id"] == user["user_id"]
    is_admin = user["role"] == "admin"

    if not is_admin and not is_owner and not public_cases:
        raise ForbiddenException("permission denied")

    now = datetime.now().strftime("%Y-%m-%d")
    access_status = "200"
    if not is_admin and not is_owner and not public_cases:
        access_status = "403"
    db.log_access.append({
        "user_id": user["user_id"], "problem_id": sub["problem_id"],
        "action": "view_log", "time": now, "status": access_status,
    }) # 存储审计日志的记录

    result = {"score": sub.get("score", 0), "counts": sub.get("counts", 0), "code": sub.get("code", "")}
    if is_admin or is_owner or public_cases:
        result["details"] = sub.get("details", [])
    return {"code": 200, "msg": "success", "data": result}


@router.put("/api/problems/{problem_id}/log_visibility")
async def configure_log_visibility(request: Request, problem_id: str, data: LogVisibilityRequest):
    user = require_admin(request)
    problem = db.problems.get(problem_id)
    if not problem:
        raise NotFoundException("problem not found")
    problem["public_cases"] = data.public_cases
    return {"code": 200, "msg": "log visibility updated",
            "data": {"problem_id": problem_id, "public_cases": problem["public_cases"]}}


@router.get("/api/logs/access/")
async def get_access_logs(
    request: Request, user_id: str = None, problem_id: str = None,
    page: int = None, page_size: int = None,
):
    user = require_admin(request)
    logs = db.log_access
    if user_id:
        logs = [l for l in logs if l.get("user_id") == user_id]
    if problem_id:
        logs = [l for l in logs if l.get("problem_id") == problem_id]
    total = len(logs)
    if page is not None:
        if page_size is None:
            raise BadRequestException
        start = (page - 1) * page_size
        logs = logs[start:start + page_size]
    elif page_size is not None:
        logs = logs[:page_size]
    return {"code": 200, "msg": "success", "data": logs}
