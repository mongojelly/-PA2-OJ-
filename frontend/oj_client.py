"""API client wrapper for the OJ backend."""

import requests

API_BASE = "http://localhost:8000"


class OJClient:
    """Session-based API client that handles cookie persistence."""

    def __init__(self, base_url=API_BASE):
        self.session = requests.Session()
        self.base_url = base_url
        self._user_info = None

    # ── Internal helpers ──

    def _get(self, path, **kwargs):
        """GET request, return parsed JSON or None."""
        try:
            resp = self.session.get(f"{self.base_url}{path}", timeout=10, **kwargs)
            return resp.json()
        except Exception:
            return None

    def _post(self, path, json=None, files=None):
        """POST request, return parsed JSON or None."""
        try:
            if files:
                resp = self.session.post(
                    f"{self.base_url}{path}", files=files, timeout=30,
                )
            else:
                resp = self.session.post(
                    f"{self.base_url}{path}", json=json, timeout=10,
                )
            return resp.json()
        except Exception:
            return None

    def _put(self, path, json=None):
        """PUT request, return parsed JSON or None."""
        try:
            resp = self.session.put(
                f"{self.base_url}{path}", json=json, timeout=10,
            )
            return resp.json()
        except Exception:
            return None

    def _delete(self, path):
        """DELETE request, return parsed JSON or None."""
        try:
            resp = self.session.delete(
                f"{self.base_url}{path}", timeout=10,
            )
            return resp.json()
        except Exception:
            return None

    @property
    def is_logged_in(self):
        return self._user_info is not None

    @property
    def username(self):
        return self._user_info.get("username", "") if self._user_info else ""

    @property
    def user_id(self):
        return self._user_info.get("user_id", "") if self._user_info else ""

    @property
    def user_role(self):
        return self._user_info.get("role", "") if self._user_info else ""

    @property
    def is_admin(self):
        return self.user_role == "admin"

    # ── Auth ──

    def register(self, username, password):
        """Register a new user, return (data, error_msg)."""
        resp = self._post("/api/users/",
            json={"username": username, "password": password})
        if resp and resp.get("code") == 200:
            return resp.get("data"), None
        msg = (resp.get("msg", "Registration failed")
               if resp else "Cannot connect to server")
        return None, msg

    def login(self, username, password):
        """Log in, return user info dict on success, None on failure."""
        resp = self._post("/api/auth/login",
            json={"username": username, "password": password})
        
        if resp and resp.get("code") == 200:
            self._user_info = resp["data"]
            return self._user_info
        self._user_info = None
        return None

    def logout(self):
        """Log out and clear session."""
        self._post("/api/auth/logout")
        self._user_info = None
        self.session = requests.Session()

    # ── Problems ──

    def list_problems(self):
        """Return list of {id, title} or empty list."""
        resp = self._get("/api/problems/")
        if resp and resp.get("code") == 200:
            return resp.get("data", [])
        return []

    def get_problem(self, problem_id):
        """Return full problem detail dict, or None."""
        resp = self._get(f"/api/problems/{problem_id}")
        if resp and resp.get("code") == 200:
            return resp.get("data")
        return None

    def add_problem(self, data):
        """Create a problem (admin). Return (data, error_msg)."""
        resp = self._post("/api/problems/", json=data)
        if resp and resp.get("code") == 200:
            return resp.get("data"), None
        msg = resp.get("msg", "Failed to create problem") if resp else "Cannot connect"
        return None, msg

    def delete_problem(self, problem_id):
        """Delete a problem (admin). Return (data, error_msg)."""
        resp = self._delete(f"/api/problems/{problem_id}")
        if resp and resp.get("code") == 200:
            return resp.get("data"), None
        msg = resp.get("msg", "Delete failed") if resp else "Cannot connect"
        return None, msg

    # ── Languages ──

    def list_languages(self):
        """Return list of language name strings."""
        resp = self._get("/api/languages/")
        if resp and resp.get("code") == 200:
            return resp.get("data", {}).get("name", [])
        return []

    def register_language(self, data):
        """Register a new language. Return (data, error_msg)."""
        resp = self._post("/api/languages/", json=data)
        if resp and resp.get("code") == 200:
            return resp.get("data"), None
        msg = resp.get("msg", "Failed") if resp else "Cannot connect"
        return None, msg

    # ── Submissions ──

    def submit_code(self, problem_id, language, code):
        """Submit code. Return {submission_id, status} or None."""
        resp = self._post("/api/submissions/", json={
            "problem_id": problem_id,
            "language": language,
            "code": code,
        })
        if resp and resp.get("code") == 200:
            return resp.get("data")
        return None

    def get_submission_result(self, submission_id):
        """Return {score, counts} or None."""
        resp = self._get(f"/api/submissions/{submission_id}")
        if resp and resp.get("code") == 200:
            return resp.get("data")
        return None

    def get_submission_log(self, submission_id):
        """Return detailed log {score, counts, details} or None."""
        resp = self._get(f"/api/submissions/{submission_id}/log")
        if resp and resp.get("code") == 200:
            return resp.get("data")
        return None

    def list_submissions(self, user_id=None, problem_id=None, status=None):
        """List submissions with optional filters. Return list or empty."""
        params = {}
        if user_id:
            params["user_id"] = user_id
        if problem_id:
            params["problem_id"] = problem_id
        if status:
            params["status"] = status
        resp = self._get("/api/submissions/", params=params)
        if resp and resp.get("code") == 200:
            return resp.get("data", {}).get("submissions", [])
        return []

    # ── Users (admin) ──

    def list_users(self):
        """List all users (admin). Return list or empty."""
        resp = self._get("/api/users/")
        if resp and resp.get("code") == 200:
            return resp.get("data", {}).get("users", [])
        return []

    def get_user(self, user_id):
        """Get user info. Return dict or None."""
        resp = self._get(f"/api/users/{user_id}")
        if resp and resp.get("code") == 200:
            return resp.get("data")
        return None

    def update_user_role(self, user_id, role):
        """Update user role (admin). Return (data, error_msg)."""
        resp = self._put(f"/api/users/{user_id}/role", json={"role": role})
        if resp and resp.get("code") == 200:
            return resp.get("data"), None
        msg = resp.get("msg", "Failed") if resp else "Cannot connect"
        return None, msg

    def create_admin(self, username, password):
        """Create admin account (admin). Return (data, error_msg)."""
        resp = self._post("/api/users/admin",
            json={"username": username, "password": password})
        if resp and resp.get("code") == 200:
            return resp.get("data"), None
        msg = resp.get("msg", "Failed") if resp else "Cannot connect"
        return None, msg

    # ── SPJ (admin) ──

    def upload_spj(self, problem_id, file_path):
        """Upload SPJ script (admin). Return (data, error_msg)."""
        try:
            with open(file_path, "rb") as f:
                files = {"file": (file_path, f, "application/octet-stream")}
                resp = self._post(f"/api/problems/{problem_id}/spj", files=files)
            if resp and resp.get("code") == 200:
                return resp.get("data"), None
            msg = resp.get("msg", "Upload failed") if resp else "Cannot connect"
            return None, msg
        except Exception as e:
            return None, str(e)

    def upload_spj_fileobj(self, problem_id, filename, fileobj):
        """Upload SPJ script from a file-like object (e.g. Streamlit uploader).
        Return (data, error_msg).
        """
        files = {"file": (filename, fileobj, "application/octet-stream")}
        resp = self._post(f"/api/problems/{problem_id}/spj", files=files)
        if resp and resp.get("code") == 200:
            return resp.get("data"), None
        msg = resp.get("msg", "Upload failed") if resp else "Cannot connect"
        return None, msg

    def delete_spj(self, problem_id):
        """Delete SPJ script (admin). Return (data, error_msg)."""
        resp = self._delete(f"/api/problems/{problem_id}/spj")
        if resp and resp.get("code") == 200:
            return resp.get("data"), None
        msg = resp.get("msg", "Delete failed") if resp else "Cannot connect"
        return None, msg
