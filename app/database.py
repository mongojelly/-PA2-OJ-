"""In-memory data store."""

import uuid
from datetime import datetime
from app.config import DEFAULT_ADMIN_USERNAME, DEFAULT_ADMIN_PASSWORD
from app.utils.security import hash_password


class Database:
    def __init__(self):
        self.reset()

    def reset(self):
        self.users = {}
        self.problems = {}
        self.submissions = {}
        self.languages = {}
        self.log_access = []
        self.sessions = {}
        self.submission_timestamps = {}

        now = datetime.now().strftime("%Y-%m-%d")
        admin_id = str(uuid.uuid4())
        self.users[admin_id] = {
            "user_id": admin_id,
            "username": DEFAULT_ADMIN_USERNAME,
            "password": hash_password(DEFAULT_ADMIN_PASSWORD),
            "role": "admin",
            "join_time": now,
            "submit_count": 0,
            "resolve_count": 0,
        }

        self.languages["python"] = {
            "name": "python", "file_ext": ".py",
            "compile_cmd": "", "run_cmd": "python {src}",
            "time_limit": 1.0, "memory_limit": 128,
        }
        self.languages["cpp"] = {
            "name": "cpp", "file_ext": ".cpp",
            "compile_cmd": "g++ {src} -o {exe}", "run_cmd": "{exe}",
            "time_limit": 1.0, "memory_limit": 128,
        }


db = Database()
