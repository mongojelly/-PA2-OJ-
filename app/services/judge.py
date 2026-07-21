"""Code judging service with memory tracking."""

import asyncio
import subprocess
import tempfile
import os
import time
import psutil
from app.database import db
from app.config import SCORE_PER_TESTCASE


async def _cleanup_proc(proc):
    """彻底关闭子进程及其 Windows Proactor 传输层，防止底层 Pipe 泄漏警告"""
    if proc is None:
        return

    try:
        if proc.returncode is None:
            proc.kill()
    except (ProcessLookupError, OSError):
        pass

    try:
        await proc.wait()
    except Exception:
        pass

    # Windows 平台核心修复：显式关闭 SubprocessTransport
    # 避免 GC 回收未关闭的 Transport 时触发 _ProactorBasePipeTransport.__del__ 闭管异常
    if hasattr(proc, "_transport") and proc._transport:
        try:
            proc._transport.close()
        except Exception:
            pass


async def judge_submission(submission_id: str):
    """Run judging in background, populate submission with results."""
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

    memory_limit = problem.get("memory_limit", 128)
    time_limit = problem.get("time_limit", 1.0)
    total_score = 0
    total_count = len(problem["testcases"]) * SCORE_PER_TESTCASE
    details = []

    for idx, tc in enumerate(problem["testcases"]):
        result = await _run_testcase(
            idx + 1, submission["code"], language,
            tc["input"], tc["output"],
            time_limit, memory_limit,
        )
        details.append(result)
        if result["result"] == "AC":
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


async def _run_testcase(tc_id, code, lang, test_input,
                        expected, time_limit, memory_limit_mb) -> dict:
    """Run one test case with time and memory monitoring."""
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            src = os.path.join(tmpdir, "solution" + lang["file_ext"])
            exe = os.path.join(tmpdir, "solution.exe")
            with open(src, "w", encoding="utf-8") as f:
                f.write(code)

            # 1. 编译阶段 (用 try ... finally 保证编译子进程的关闭)
            if lang.get("compile_cmd"):
                cmd = lang["compile_cmd"]\
                    .replace("{src}", src)\
                    .replace("{exe}", exe)
                proc = await asyncio.create_subprocess_shell(
                    cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                try:
                    try:
                        _, _ = await asyncio.wait_for(
                            proc.communicate(), timeout=time_limit)
                    except asyncio.TimeoutError:
                        return {"id": tc_id, "result": "CE", "time": 0, "memory": 0}

                    if proc.returncode != 0:
                        return {"id": tc_id, "result": "CE", "time": 0, "memory": 0}
                finally:
                    await _cleanup_proc(proc)

            # 2. 运行阶段 (用 try ... finally 保证运行子进程的关闭)
            run_cmd = lang["run_cmd"]\
                .replace("{src}", src)\
                .replace("{exe}", exe)

            start = time.time()
            proc = await asyncio.create_subprocess_shell(
                run_cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

            try:
                peak_memory_kb = 0
                mle_hit = False
                mem_limit_bytes = memory_limit_mb * 1024 * 1024

                try:
                    p_monitor = psutil.Process(proc.pid)

                    async def _monitor_memory():
                        nonlocal peak_memory_kb, mle_hit
                        while True:
                            try:
                                if not p_monitor.is_running():
                                    break
                                mem = p_monitor.memory_info().rss
                                peak_memory_kb = max(peak_memory_kb, mem // 1024)
                                if mem > mem_limit_bytes:
                                    mle_hit = True
                                    if proc.returncode is None:
                                        try:
                                            proc.kill()
                                        except Exception:
                                            pass
                                    break
                                for child in p_monitor.children():
                                    try:
                                        cmem = child.memory_info().rss
                                        peak_memory_kb = max(peak_memory_kb, cmem // 1024)
                                        if cmem > mem_limit_bytes:
                                            mle_hit = True
                                            if proc.returncode is None:
                                                try:
                                                    proc.kill()
                                                except Exception:
                                                    pass
                                            break
                                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                                        pass
                            except (psutil.NoSuchProcess, psutil.AccessDenied):
                                break
                            await asyncio.sleep(0.02)

                    monitor_task = asyncio.create_task(_monitor_memory())

                    try:
                        stdout, _ = await asyncio.wait_for(
                            proc.communicate(input=test_input.encode()),
                            timeout=time_limit,
                        )
                    except asyncio.TimeoutError:
                        if proc.returncode is None:
                            try:
                                proc.kill()
                            except Exception:
                                pass
                        monitor_task.cancel()
                        try:
                            await monitor_task
                        except asyncio.CancelledError:
                            pass
                        return {"id": tc_id, "result": "TLE",
                                "time": round(time_limit, 2),
                                "memory": peak_memory_kb}

                    monitor_task.cancel()
                    try:
                        await monitor_task
                    except asyncio.CancelledError:
                        pass
                    elapsed = time.time() - start

                except psutil.NoSuchProcess:
                    try:
                        stdout, _ = await asyncio.wait_for(
                            proc.communicate(input=test_input.encode()),
                            timeout=time_limit,
                        )
                    except asyncio.TimeoutError:
                        if proc.returncode is None:
                            try:
                                proc.kill()
                            except Exception:
                                pass
                        return {"id": tc_id, "result": "TLE",
                                "time": round(time_limit, 2), "memory": 0}
                    elapsed = time.time() - start

                if mle_hit:
                    return {"id": tc_id, "result": "MLE",
                            "time": round(elapsed, 2),
                            "memory": peak_memory_kb}

                if proc.returncode != 0:
                    return {"id": tc_id, "result": "RE",
                            "time": round(elapsed, 2),
                            "memory": peak_memory_kb}

                actual = stdout.decode().strip()
                expected_clean = expected.strip()
                if actual == expected_clean:
                    return {"id": tc_id, "result": "AC",
                            "time": round(elapsed, 2),
                            "memory": peak_memory_kb}
                return {"id": tc_id, "result": "WA",
                        "time": round(elapsed, 2),
                        "memory": peak_memory_kb}

            finally:
                await _cleanup_proc(proc)

    except Exception:
        return {"id": tc_id, "result": "UNK",
                "time": 0, "memory": 0}