"""In-memory data store."""

import sys
import uuid
from datetime import datetime
from app.config import BASE_DIR, DEFAULT_ADMIN_USERNAME, DEFAULT_ADMIN_PASSWORD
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
            "name": "python", "file_ext": ".py", "compile_cmd": "",
            "run_cmd": f"{sys.executable} {{src}}",
            "time_limit": 1.0, "memory_limit": 128,
        }

        # # preset data for demo
        # now = datetime.now().strftime("%Y-%m-%d")
        # user_id = str(uuid.uuid4())
        # self.users[user_id] = {
        #     "user_id": user_id,
        #     "username": "wgd",
        #     "password": hash_password("mongojelly"),
        #     "role": "user",
        #     "join_time": now,
        #     "submit_count": 0,
        #     "resolve_count": 0,
        # }

        # self.problems["sum_2"] = {
        #     "id": "sum_2", 
        #     "title": "两数之和",
        #     "description": "输入两个整数 a 和 b，输出它们的和。",
        #     "input_description": "一行，两个整数 a 和 b，空格分隔。",
        #     "output_description": "一行，一个整数，表示 a + b 的值。",
        #     "samples": [{"input": "1 2\n", "output": "3\n"}],
        #     "constraints": "|a|, |b| <= 10^9",
        #     "testcases": [
        #         {"input": "1 2\n", "output": "3\n"},
        #         {"input": "100 -50\n", "output": "50\n"},
        #         {"input": "0 0\n", "output": "0\n"},
        #     ],
        #     "hint": "注意可能有负数",
        #     "source": "A+B Problem",
        #     "tags": ["入门", "基础"],
        #     "time_limit": 1.0,
        #     "memory_limit": 128,
        #     "author": "teacher",
        #     "difficulty": "入门",
        #     "judge_mode": "standard",
        # }

        # self.problems["max_of_3"] = {
        #     "id": "max_of_3",
        #     "title": "三个数中的最大值",
        #     "description": "输入三个整数，输出其中的最大值。",
        #     "input_description": "一行，三个整数 a、b、c，空格分隔。",
        #     "output_description": "一行，一个整数，表示三个数中的最大值。",
        #     "samples": [{"input": "3 7 5\n", "output": "7\n"}],
        #     "constraints": "|a|, |b|, |c| <= 10^6",
        #     "testcases": [
        #         {"input": "3 7 5\n", "output": "7\n"},
        #         {"input": "-5 -2 -8\n", "output": "-2\n"},
        #         {"input": "10 10 10\n", "output": "10\n"},
        #         {"input": "100 0 50\n", "output": "100\n"},
        #     ],
        #     "hint": "",
        #     "source": "",
        #     "tags": ["条件判断"],
        #     "time_limit": 1.0,
        #     "memory_limit": 128,
        #     "author": "teacher",
        #     "difficulty": "入门",
        #     "judge_mode": "standard",
        # }

        # self.problems["unordered_output"] = {
        #     "id": "unordered_output",
        #     "title": "顺序无关输出",
        #     "description": "输入两个整数 a 和 b，输出它们的和与差。两行输出，顺序可以任意。",
        #     "input_description": "一行，两个整数 a 和 b，空格分隔。",
        #     "output_description": "两行，每行一个整数，分别表示 a+b 和 a-b（顺序可互换）。",
        #     "samples": [{"input": "5 3\n", "output": "8\n2\n"}],
        #     "constraints": "|a|, |b| <= 10^9",
        #     "testcases": [
        #         {"input": "5 3\n", "output": "8\n2\n"},
        #         {"input": "10 10\n", "output": "20\n0\n"},
        #         {"input": "1 -5\n", "output": "-4\n6\n"},
        #     ],
        #     "hint": "输出两行，顺序任意。",
        #     "source": "",
        #     "tags": ["spj", "顺序无关"],
        #     "time_limit": 1.0,
        #     "memory_limit": 128,
        #     "author": "teacher",
        #     "difficulty": "入门",
        #     "judge_mode": "spj",
        #     "spj_path": str(BASE_DIR.parent / "tests" / "test_spj_problem.py"),
        # }
db = Database()
