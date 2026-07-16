"""Language registry service."""

from app.database import db
from app.utils.exceptions import BadRequestException


def register_language(name, file_ext, run_cmd, compile_cmd="", time_limit=1.0, memory_limit=128):
    if not name or not file_ext or not run_cmd:
        raise BadRequestException("missing required fields")
    if name in db.languages:
        raise BadRequestException(f"language '{name}' already exists")
    db.languages[name] = {
        "name": name, "file_ext": file_ext,
        "compile_cmd": compile_cmd, "run_cmd": run_cmd,
        "time_limit": time_limit, "memory_limit": memory_limit,
    }
    return {"name": name}


def get_languages():
    return {"name": list(db.languages.keys())}
