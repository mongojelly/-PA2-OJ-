"""Pydantic models for request/response schemas."""

from pydantic import BaseModel, Field
from typing import Optional


class LoginRequest(BaseModel):
    username: Optional[str] = None
    password: Optional[str] = None


class RegisterRequest(BaseModel):
    username: Optional[str] = None
    password: Optional[str] = None


class RoleUpdateRequest(BaseModel):
    role: str


class ProblemCreate(BaseModel):
    id: str
    title: str
    description: str
    input_description: str
    output_description: str
    samples: list
    constraints: str
    testcases: list
    hint: Optional[str] = ""
    source: Optional[str] = ""
    tags: Optional[list] = []
    time_limit: Optional[float] = 3.0
    memory_limit: Optional[int] = 128
    author: Optional[str] = ""
    difficulty: Optional[str] = ""
    judge_mode: Optional[str] = "standard"

class SubmissionRequest(BaseModel):
    problem_id: str
    language: str
    code: str


class LanguageRegister(BaseModel):
    name: str
    file_ext: str
    compile_cmd: Optional[str] = ""
    run_cmd: str
    time_limit: Optional[float] = 1.0
    memory_limit: Optional[int] = 128


class LogVisibilityRequest(BaseModel):
    public_cases: bool = False
