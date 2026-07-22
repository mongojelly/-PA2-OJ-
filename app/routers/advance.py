"""Advance 1: Special Judge - SPJ script management routes."""

import os
from fastapi import APIRouter, Request, UploadFile, File
from app.config import BASE_DIR
from app.database import db
from app.utils.exceptions import NotFoundException, BadRequestException
from app.auth import require_admin

router = APIRouter(tags=["advance"])

SPJ_DIR = BASE_DIR / "spj"
MAX_SPJ_SIZE = 1024 * 1024  # 1 MB

# language-specific dangerous patterns for SPJ content safety scan
_DANGEROUS_PATTERNS = {
    ".py": [
        "import os", "from os import", "import subprocess",
        "from subprocess import", "import shutil", "import ctypes",
        "from ctypes import", "import socket", "from socket import",
        "import multiprocessing", "import signal",
        "__import__", "eval(", "exec(", "compile(",
        "open(", "open (", "file(", "file (",
        "os.system", "os.popen", "os.spawn", "os.execl",
        "os.kill", "os.remove", "os.unlink", "os.rmdir",
        "os.chmod", "os.chown", "os.chdir",
        "subprocess.call", "subprocess.Popen", "subprocess.run",
        "subprocess.check_output", "subprocess.getoutput",
        "shutil.rmtree", "shutil.move", "shutil.copy",
        "shutil.chown", "shutil.copytree",
        "Path.read", "Path.write", "Path.unlink", "Path.rmdir",
        "__builtins__", "__builtins__.", "builtins.",
        "sys.modules", "sys.path",
        "pickle.load", "pickle.dump", "marshal.",
        "ctypes.CDLL", "ctypes.WinDLL", "ctypes.cdll",
        "ctypes.CFUNCTYPE", "ctypes.POINTER",
        "socket.bind", "socket.connect", "socket.listen",
        "socket.send", "socket.recv",
        "http.client", "urllib.request", "requests.",
    ],
    ".cpp": [
        "system(", "popen(", "exec(", "execve(",
        "fork(", "clone(", "vfork(",
        "kill(", "signal(", "raise(",
        "remove(", "unlink(", "rename(",
        "chmod(", "chown(", "chdir(", "mkdir(", "rmdir(",
        "fopen(", "fwrite(", "fprintf(",
        "dlopen(", "dlsym(", "dlclose(",
        "socket(", "bind(", "connect(", "listen(", "accept(",
        "send(", "recv(",
        "CreateProcess", "WinExec", "ShellExecute",
        "WriteProcessMemory", "CreateRemoteThread",
        "RegOpenKey", "RegCreateKey", "RegSetValue",
    ],
    ".c": [
        "system(", "popen(", "exec(", "execve(",
        "fork(", "clone(", "vfork(",
        "kill(", "signal(", "raise(",
        "remove(", "unlink(", "rename(",
        "chmod(", "chown(", "chdir(", "mkdir(", "rmdir(",
        "fopen(", "fwrite(", "fprintf(",
        "dlopen(", "dlsym(", "dlclose(",
        "socket(", "bind(", "connect(", "listen(", "accept(",
        "send(", "recv(",
        "CreateProcess", "WinExec", "ShellExecute",
    ],
    ".sh": [
        "rm ", "rm -", "rmdir ",
        "mv ", "cp ", "dd ", "mkfs.", "fdisk",
        "chmod", "chown", "chattr",
        "wget", "curl", "nc ", "netcat",
        "telnet", "ssh ", "scp ", "sftp",
        "kill ", "pkill", "killall",
        "nohup", "disown", "setsid",
        "exec ", "source /", ". /",
        "bash -", "sh -c", "/bin/sh", "/bin/bash",
        "sudo", "su ", "passwd", "useradd", "usermod",
        "apt", "yum", "pip ", "npm ", "gem ",
        ">/dev", "2>/dev", "&>/dev", ">/dev/null",
        ":(){ :|&: };:",  # fork bomb
    ],
    ".java": [
        "Runtime.getRuntime().exec",
        "Runtime.getRuntime().load",
        "ProcessBuilder", "Process.",
        "java.lang.reflect", "sun.misc.Unsafe",
        "System.exit", "Runtime.halt",
        "File.delete", "File.createTempFile",
        "FileOutputStream", "FileInputStream",
        "RandomAccessFile", "FileWriter", "FileReader",
        "Socket(", "ServerSocket(",
        "DatagramSocket", "URL(", "URLConnection",
        "MethodHandle", "VarHandle",
        "Unsafe.allocateInstance", "Unsafe.defineClass",
    ],
    ".js": [
        "require(", "import ", "import(",
        "child_process", "exec(", "execSync(",
        "spawn(", "spawnSync(", "fork(",
        "process.exit", "process.kill",
        "global.", "globalThis.",
        "eval(", "Function(", "constructor",
        "fetch(", "XMLHttpRequest", "WebSocket",
        "fs.", "fs/promises", "path.",
        "net.", "dgram.", "cluster.",
        "child_process.fork", "worker.",
        "os.", "process.env", "process.argv",
        "require.resolve", "require.cache",
        "vm.", "vm2", "isolated-vm",
    ],
}


def _check_script_safety(content: str, ext: str) -> None:
    """Scan uploaded SPJ script for dangerous patterns based on language."""
    patterns = _DANGEROUS_PATTERNS.get(ext, [])
    if not patterns:
        return
    lines = content.splitlines()
    for i, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", "//", "/*", "*", "--")):
            continue
        for pattern in patterns:
            if pattern in stripped:
                raise BadRequestException(
                    f"security: dangerous pattern [{pattern}] found at line {i}"
                )


@router.post("/api/problems/{problem_id}/spj")
async def upload_spj(request: Request, problem_id: str, file: UploadFile = File(...)):
    """Upload or replace SPJ script for a problem (admin only)."""
    user = require_admin(request)

    if problem_id not in db.problems:
        raise NotFoundException("problem not found")

    if not file.filename:
        raise BadRequestException("no file provided")

    ext = os.path.splitext(file.filename)[1].lower()
    allowed = {".py", ".cpp", ".c", ".java", ".js", ".txt", ".sh"}
    if ext not in allowed:
        msg = "file type " + ext + " not supported, allowed: " + str(sorted(allowed))
        raise BadRequestException(msg)

    content = await file.read()
    if not content:
        raise BadRequestException("empty file")

    if len(content) > MAX_SPJ_SIZE:
        raise BadRequestException(f"file too large (max {MAX_SPJ_SIZE // 1024} KB)")

    # Content safety check for all text-based script types
    decoded = content.decode("utf-8", errors="replace")
    _check_script_safety(decoded, ext)

    os.makedirs(SPJ_DIR, exist_ok=True)
    spj_path = os.path.join(SPJ_DIR, f"{problem_id}{ext}")

    is_replacement = os.path.exists(spj_path)

    with open(spj_path, "wb") as f:
        f.write(content)

    db.problems[problem_id]["spj_path"] = spj_path
    db.problems[problem_id]["judge_mode"] = "spj"

    msg = "spj replaced" if is_replacement else "spj uploaded"
    return {
        "code": 200,
        "msg": msg,
        "data": {"problem_id": problem_id, "spj_path": spj_path},
    }


@router.delete("/api/problems/{problem_id}/spj")
async def delete_spj(request: Request, problem_id: str):
    """Delete SPJ script for a problem (admin only)."""
    user = require_admin(request)

    if problem_id not in db.problems:
        raise NotFoundException("problem not found")

    spj_path = db.problems[problem_id].get("spj_path")
    if not spj_path or not os.path.exists(spj_path):
        raise NotFoundException("spj script not found")

    os.remove(spj_path)
    db.problems[problem_id].pop("spj_path", None)
    if db.problems[problem_id].get("judge_mode") == "spj":
        db.problems[problem_id]["judge_mode"] = "standard"

    return {
        "code": 200,
        "msg": "spj deleted",
        "data": {"problem_id": problem_id},
    }
