"""Step 6: Admin routes for reset, export, import."""

import json
from typing import Optional
import uuid
import os
from fastapi import APIRouter, Request, UploadFile, File
from app.database import db
from app.utils.exceptions import BadRequestException, UnauthorizedException, ForbiddenException
from app.auth import require_admin
from app.config import BASE_DIR
from pathlib import Path

router = APIRouter(tags=["admin"])


def _read_spj_file(spj_path):
    """Read SPJ script content from disk, return empty string if not found."""
    if spj_path and os.path.exists(spj_path):
        try:
            with open(spj_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception:
            pass
    return ""


@router.post("/api/reset/")
async def reset_system(request: Request):
    user = require_admin(request)
    db.reset()
    request.session.clear()
    return {"code": 200, "msg": "system reset successfully", "data": None}


@router.get("/api/export/")
async def export_data(request: Request):
    user = require_admin(request)
    return {"code": 200, "msg": "success", "data": {
        "users": [{
            "user_id": u["user_id"], "username": u["username"],
            "password": u["password"],
            "role": u.get("role", "user"), "join_time": u.get("join_time", ""),
            "submit_count": u.get("submit_count", 0),
            "resolve_count": u.get("resolve_count", 0),
        } for u in db.users.values()],
        "problems": [{
            "id": p.get("id", ""), "title": p.get("title", ""),
            "description": p.get("description", ""),
            "input_description": p.get("input_description", ""),
            "output_description": p.get("output_description", ""),
            "samples": p.get("samples", []),
            "constraints": p.get("constraints", ""),
            "testcases": p.get("testcases", []),
            "hint": p.get("hint", ""), "source": p.get("source", ""),
            "tags": p.get("tags", []),
            "time_limit": p.get("time_limit", 3.0),
            "memory_limit": p.get("memory_limit", 128),
            "author": p.get("author", ""), 
            "difficulty": p.get("difficulty", ""),
            "public_cases": p.get("public_cases", False),
            "judge_mode": p.get("judge_mode", "standard"),
            "spj_content": _read_spj_file(p.get("spj_path")),
        } for p in db.problems.values()],
        "submissions": [{
            "submission_id": s["submission_id"], "user_id": s["user_id"],
            "problem_id": s["problem_id"], "language": s.get("language", ""),
            "code": s.get("code", ""), "status": s.get("status", ""),
            "details": s.get("details", []),
            "score": s.get("score", 0), "counts": s.get("counts", 0),
        } for s in db.submissions.values()],
    }}


@router.post("/api/import/")
async def import_data(request: Request, file: Optional[UploadFile] = File(None)):
    user = require_admin(request)
    if file is None:
        raise BadRequestException("no file uploaded")
    if not file.filename or not file.filename.endswith(".json"):
        raise BadRequestException("only JSON files supported")
    try:
        content = await file.read()
        if not content:
            raise BadRequestException("empty file")
        data = json.loads(content.decode("utf-8"))
    except json.JSONDecodeError:
        raise BadRequestException("invalid JSON format")
    except Exception:
        raise BadRequestException("failed to read file")

    if not isinstance(data, dict):
        raise BadRequestException("data must be a JSON object")

    if "users" in data and isinstance(data["users"], list):
        for ud in data["users"]:
            required = ["user_id", "username", "password", "role", "join_time"]
            if not all(f in ud for f in required):
                raise BadRequestException(f"user missing required fields: {required}")
            uid = str(ud["user_id"])
            db.users[uid] = {
                "user_id": uid, "username": ud["username"],
                "password": ud["password"], "role": ud["role"],
                "join_time": ud["join_time"],
                "submit_count": ud.get("submit_count", 0),
                "resolve_count": ud.get("resolve_count", 0),
            }

    if "problems" in data and isinstance(data["problems"], list):
        for pd in data["problems"]:
            required = ["id", "title", "description", "input_description",
                        "output_description", "samples", "constraints", "testcases"]
            if not all(f in pd for f in required):
                raise BadRequestException(f"problem missing required fields: {required}")
            pid = pd["id"]
            db.problems[pid] = {
                "id": pid, "title": pd.get("title", ""),
                "description": pd.get("description", ""),
                "input_description": pd.get("input_description", ""),
                "output_description": pd.get("output_description", ""),
                "samples": pd.get("samples", []),
                "constraints": pd.get("constraints", ""),
                "testcases": pd.get("testcases", []),
                "hint": pd.get("hint", ""), "source": pd.get("source", ""),
                "tags": pd.get("tags", []),
                "time_limit": pd.get("time_limit", 3.0),
                "memory_limit": pd.get("memory_limit", 128),
                "author": pd.get("author", ""), 
                "difficulty": pd.get("difficulty", ""),
                "judge_mode": pd.get("judge_mode", "standard"),
                "public_cases": pd.get("public_cases", False),
                "judge_mode": pd.get("judge_mode", "standard"),
            }
            spj_content = pd.get("spj_content", "")
            if spj_content:
                spj_dir = BASE_DIR / "spj"
                os.makedirs(str(spj_dir), exist_ok=True)
                spj_path = os.path.join(str(spj_dir), f"{pid}.py")
                with open(spj_path, "w", encoding="utf-8") as f:
                    f.write(spj_content)
                db.problems[pid]["spj_path"] = spj_path
                db.problems[pid]["judge_mode"] = "spj"

    if "submissions" in data and isinstance(data["submissions"], list):
        for sd in data["submissions"]:
            sid = str(sd.get("submission_id", str(uuid.uuid4())))
            db.submissions[sid] = {
                "submission_id": sid, "user_id": sd.get("user_id", ""),
                "problem_id": sd.get("problem_id", ""),
                "language": sd.get("language", ""), "code": sd.get("code", ""),
                "status": sd.get("status", "pending"),
                "details": sd.get("details", []),
                "score": sd.get("score", 0), "counts": sd.get("counts", 0),
            }

    return {"code": 200, "msg": "import success", "data": None}
