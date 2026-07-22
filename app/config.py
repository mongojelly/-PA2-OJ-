"""Application configuration settings."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
SESSION_SECRET_KEY = "simple-oj-session-secret-key-2025"
DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = "admintestpassword"
PROBLEMS_DIR = BASE_DIR / "problems"
SPJ_DIR = BASE_DIR / "spj"
os.makedirs(PROBLEMS_DIR, exist_ok=True)
DEFAULT_TIME_LIMIT = 3.0
DEFAULT_MEMORY_LIMIT = 128
MAX_SUBMISSIONS_PER_MINUTE = 3
SCORE_PER_TESTCASE = 10
