"""Step 1: Problem CRUD routes."""

from fastapi import APIRouter, Request
from app.database import db
from app.schemas.models import ProblemCreate
from app.utils.exceptions import NotFoundException, BadRequestException, ConflictException
from app.auth import require_login, require_admin

router = APIRouter(tags=["problems"])


@router.get("/api/problems/")
async def list_problems(request: Request):
    user = require_login(request)
    problems = [{"id": pid, "title": p.get("title", "")} for pid, p in db.problems.items()]
    return {"code": 200, "msg": "success", "data": problems}


@router.post("/api/problems/")
async def add_problem(request: Request, data: ProblemCreate):
    user = require_login(request)
    if not data.id or not data.title or not data.description or not data.input_description or not data.output_description or not data.samples or not data.constraints or not data.testcases:
        raise BadRequestException("missing required fields")
    
    if data.id in db.problems:
        raise ConflictException(f"problem id '{data.id}' already exists")
    
    db.problems[data.id] = {
        "id": data.id, "title": data.title, "description": data.description,
        "input_description": data.input_description,
        "output_description": data.output_description,
        "samples": data.samples, 
        "constraints": data.constraints,
        "testcases": data.testcases,
        "hint": data.hint or "", 
        "source": data.source or "",
        "tags": data.tags or [],
        "time_limit": data.time_limit or 3.0,
        "memory_limit": data.memory_limit or 128,
        "author": data.author or "", 
        "difficulty": data.difficulty or "",
        "judge_mode": data.judge_mode or "standard",
    }
    return {"code": 200, "msg": "add success", "data": {"id": data.id}}


@router.get("/api/problems/{problem_id}")
async def get_problem(request: Request, problem_id: str):
    user = require_login(request)
    p = db.problems.get(problem_id)
    if not p:
        raise NotFoundException("problem not found")
    return {
        "code": 200, 
        "msg": "success", 
        "data": {
            "id": p.get("id", ""), "title": p.get("title", ""),
            "description": p.get("description", ""),
            "input_description": p.get("input_description", ""),
            "output_description": p.get("output_description", ""),
            "samples": p.get("samples", []),
            "constraints": p.get("constraints", ""),
            "testcases": p.get("testcases", []),
            "hint": p.get("hint", ""), 
            "source": p.get("source", ""),
            "tags": p.get("tags", []),
            "time_limit": p.get("time_limit", 3.0),
            "memory_limit": p.get("memory_limit", 128),
            "author": p.get("author", ""), 
            "difficulty": p.get("difficulty", ""),
            "judge_mode": p.get("judge_mode", "standard"),
            "spj_path": p.get("spj_path") or "",
        }
    }


@router.delete("/api/problems/{problem_id}")
async def delete_problem(request: Request, problem_id: str):
    user = require_admin(request)
    if problem_id not in db.problems:
        raise NotFoundException("problem not found")
    del db.problems[problem_id]
    return {"code": 200, "msg": "delete success", "data": {"id": problem_id}}
