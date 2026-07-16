"""Code judging service."""

import asyncio
import subprocess
import tempfile
import os
import time
from app.database import db
from app.config import SCORE_PER_TESTCASE


async def judge_submission(submission_id: str):
    submission = db.submissions.get(submission_id)
    if not submission:
        return

    problem = db.problems.get(submission["problem_id"])
    if not problem:
        submission["status"] = "error"
        return

    language = db.languages.get(submission["language"])
    if not language:
        submission["status"] = "error"
        return

    time_limit = problem.get("time_limit", 1.0)
    total_score = 0
    total_count = len(problem["testcases"]) * SCORE_PER_TESTCASE
    details = []

    for idx, tc in enumerate(problem["testcases"]):
        result = await _run_testcase(
            submission["code"], language, tc["input"], tc["output"], time_limit,
        )
        details.append({
            "id": idx + 1,
            "result": result["status"],
            "time": result.get("time", 0),
            "memory": result.get("memory", 0),
        })
        if result["status"] == "AC":
            total_score += SCORE_PER_TESTCASE

    submission["status"] = "success"
    submission["score"] = total_score
    submission["counts"] = total_count
    submission["details"] = details

    user = db.users.get(submission["user_id"])
    if user:
        user["submit_count"] = user.get("submit_count", 0) + 1
        resolved = set()
        for sid, s in db.submissions.items():
            if s.get("user_id") == submission["user_id"] and s.get("score", 0) > 0:
                resolved.add(s.get("problem_id"))
        user["resolve_count"] = len(resolved)


async def _run_testcase(code, lang, test_input, expected, time_limit):
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            src = os.path.join(tmpdir, "solution" + lang["file_ext"])
            exe = os.path.join(tmpdir, "solution.exe")
            with open(src, "w", encoding="utf-8") as f:
                f.write(code)

            if lang.get("compile_cmd"):
                cmd = lang["compile_cmd"].replace("{src}", src).replace("{exe}", exe)
                proc = await asyncio.create_subprocess_shell(
                    cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                try:
                    _, _ = await asyncio.wait_for(proc.communicate(), timeout=time_limit)
                except asyncio.TimeoutError:
                    return {"status": "CE", "time": 0, "memory": 0}
                if proc.returncode != 0:
                    return {"status": "CE", "time": 0, "memory": 0}

            run_cmd = lang["run_cmd"].replace("{src}", src).replace("{exe}", exe)
            start = time.time()
            proc = await asyncio.create_subprocess_shell(
                run_cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            try:
                stdout, _ = await asyncio.wait_for(
                    proc.communicate(input=test_input.encode()), timeout=time_limit)
            except asyncio.TimeoutError:
                try:
                    proc.kill()
                except Exception:
                    pass
                return {"status": "TLE", "time": time_limit, "memory": 0}
            elapsed = time.time() - start
            if proc.returncode != 0:
                return {"status": "RE", "time": round(elapsed, 2), "memory": 0}
            if stdout.decode().strip() == expected.strip():
                return {"status": "AC", "time": round(elapsed, 2), "memory": 0}
            return {"status": "WA", "time": round(elapsed, 2), "memory": 0}
    except Exception:
        return {"status": "UNK", "time": 0, "memory": 0}
