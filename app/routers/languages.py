"""Step 2: Language management routes."""

from fastapi import APIRouter, Request
from app.schemas.models import LanguageRegister
from app.auth import require_login
from app.services.language_registry import register_language, get_languages

router = APIRouter(tags=["languages"])


@router.post("/api/languages/")
async def create_language(request: Request, data: LanguageRegister):
    user = require_login(request)
    result = register_language(
        name=data.name, file_ext=data.file_ext, run_cmd=data.run_cmd,
        compile_cmd=data.compile_cmd or "",
        time_limit=data.time_limit or 1.0, memory_limit=data.memory_limit or 128,
    )
    return {"code": 200, "msg": "language registered", "data": result}


@router.get("/api/languages/")
async def list_languages():
    result = get_languages()
    return {"code": 200, "msg": "success", "data": result}
