"""Step 2 & 3: Submission/judge routes."""

import uuid
import time
import asyncio
from fastapi import APIRouter, Request
from app.database import db
from app.schemas.models import SubmissionRequest
from app.utils.exceptions import (
    NotFoundException, BadRequestException, ForbiddenException, RateLimitException
)
from app.auth import require_login, require_admin
from app.services.judge import judge_submission
from app.config import MAX_SUBMISSIONS_PER_MINUTE

router = APIRouter(tags=["submissions"])


@router.post("/api/submissions/")
async def submit_code(request: Request, data: SubmissionRequest):
    user = require_login(request)
    if not data.problem_id or not data.language or not data.code:
        raise BadRequestException("missing required fields")
    if data.problem_id not in db.problems:
        raise NotFoundException("problem not found")
    if data.language not in db.languages:
        raise NotFoundException("language not found")

    now = time.time()
    timestamps = db.submission_timestamps.get(user["user_id"], [])
    timestamps = [t for t in timestamps if now - t < 60]
    if len(timestamps) >= MAX_SUBMISSIONS_PER_MINUTE:
        raise RateLimitException()
    timestamps.append(now)
    db.submission_timestamps[user["user_id"]] = timestamps

    sid = str(uuid.uuid4())
    db.submissions[sid] = {
        "submission_id": sid,
        "user_id": user["user_id"],
        "problem_id": data.problem_id,
        "language": data.language,
        "code": data.code,
        "status": "pending",
        "score": 0, 
        "counts": 0, 
        "details": [],
    }
    asyncio.create_task(judge_submission(sid))
    return {"code": 200, "msg": "success", "data": {"submission_id": sid, "status": "pending"}}


@router.get("/api/submissions/{submission_id}")
async def get_submission_result(request: Request, submission_id: str):
    user = require_login(request)
    sub = db.submissions.get(submission_id)
    if not sub:
        raise NotFoundException("submission not found")
    if sub["user_id"] != user["user_id"] and user["role"] != "admin":
        raise ForbiddenException("permission denied")
    return {"code": 200, "msg": "success",
            "data": {"score": sub.get("score", 0), "counts": sub.get("counts", 0)}}


@router.get("/api/submissions/")
async def list_submissions(
    request: Request, user_id: str = None, problem_id: str = None,
    status: str = None, page: int = None, page_size: int = None,
):
    current_user = require_login(request)
    if not user_id and not problem_id:
        raise BadRequestException("user_id or problem_id is required")
    if page is not None and page_size is None:
        raise BadRequestException("page_size is required when page is provided")

    if not user_id and current_user["role"] != "admin":
        user_id = current_user["user_id"]
    if user_id and user_id != current_user["user_id"] and current_user["role"] != "admin":
        raise ForbiddenException("permission denied")

    results = []
    for sid, sub in db.submissions.items():
        if user_id and sub["user_id"] != user_id:
            continue
        if problem_id and sub["problem_id"] != problem_id:
            continue
        if status and sub.get("status") != status:
            continue
        results.append(sub)

    total = len(results)
    if page is not None and page_size is not None:
        start = (page - 1) * page_size
        results = results[start:start + page_size]
    elif page_size is not None:
        results = results[:page_size]

    out = []
    for sub in results:
        entry = {"submission_id": sub["submission_id"], "status": sub.get("status", "")}
        if sub.get("status") == "success":
            entry["score"] = sub.get("score", 0)
            entry["counts"] = sub.get("counts", 0)
        out.append(entry)

    return {"code": 200, "msg": "success", "data": {"total": total, "submissions": out}}


@router.put("/api/submissions/{submission_id}/rejudge")
async def rejudge_submission(request: Request, submission_id: str):
    user = require_admin(request)
    sub = db.submissions.get(submission_id)
    if not sub:
        raise NotFoundException("submission not found")
    sub["status"] = "pending"
    sub["score"] = 0
    sub["details"] = []
    asyncio.create_task(judge_submission(submission_id))
    return {"code": 200, "msg": "rejudge started",
            "data": {"submission_id": submission_id, "status": "pending"}}
