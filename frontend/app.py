"""Streamlit frontend for Simple OJ System."""

import streamlit as st
import time
from oj_client import OJClient

st.set_page_config(page_title="Simple OJ", layout="wide")

if "client" not in st.session_state:
    st.session_state.client = OJClient()

client = st.session_state.client


def show_login_page():
    """Render the login or registration form."""
    st.title("Simple OJ System")
    st.markdown("Please log in or register to continue.")

    mode = st.radio("Mode", ["Log In", "Register"],
                    horizontal=True, label_visibility="collapsed")

    with st.form("auth_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if mode == "Register":
            password_confirm = st.text_input("Confirm Password", type="password")
        submitted = st.form_submit_button(mode, use_container_width=True)

        if submitted:
            if not username or not password:
                st.error("Please enter both username and password.")
            elif mode == "Register":
                if password != password_confirm:
                    st.error("Passwords do not match.")
                else:
                    data, err = client.register(username, password)
                    if data:
                        st.success("Registration successful! Please log in.")
                    else:
                        st.error(err)
            else:
                result = client.login(username, password)
                if result:
                    st.success(f"Welcome, {result["username"]}!")
                    st.rerun()
                else:
                    st.error("Login failed. Check your username and password.")


def show_main_page():
    """Render the main application after login."""
    st.title("Simple OJ System")

    with st.sidebar:
        st.markdown(f"**User:** {client.username}")
        st.markdown(f"**Role:** {client.user_role}")
        if st.button("Log Out", use_container_width=True):
            client.logout()
            st.rerun()

    tabs = ["Submit Code", "View Results"]
    if client.is_admin:
        tabs.append("Admin")
    tab_list = st.tabs(tabs)
    tab_submit, tab_results = tab_list[0], tab_list[1]
    tab_admin = tab_list[2] if len(tab_list) > 2 else None

    # ═══ Submit Code ═══
    with tab_submit:
        problems = client.list_problems()
        if not problems:
            st.info("No problems available.")
            st.info("Admin users can add problems in the Admin tab.")
        else:
            problem_map = {p["title"]: p["id"] for p in problems}
            selected_title = st.selectbox("Select Problem", list(problem_map.keys()))
            problem_id = problem_map[selected_title]
            detail = client.get_problem(problem_id)
            if detail:
                with st.expander("Description", expanded=False):
                    st.markdown(detail.get("description", ""))
                    c1, c2 = st.columns(2)
                    c1.markdown("**Input:** " + detail.get("input_description", ""))
                    c2.markdown("**Output:** " + detail.get("output_description", ""))
                    for s in detail.get("samples", []):
                        st.code(f"Input: {s["input"]}", language="text")
                        st.code(f"Output: {s["output"]}", language="text")
            languages = client.list_languages()
            if not languages:
                st.warning("No languages registered.")
            else:
                lang = st.selectbox("Language", languages)
                code = st.text_area("Code", height=250,
                    placeholder="Write your code here...")
                if st.button("Submit", type="primary", use_container_width=True):
                    if not code.strip():
                        st.error("Code cannot be empty.")
                    else:
                        with st.spinner("Submitting..."):
                            result = client.submit_code(problem_id, lang, code)
                            if result:
                                st.session_state.latest_sid = result["submission_id"]
                                st.success(f"Submitted! ID: {result["submission_id"]}")
                            else:
                                st.error("Submission failed.")

    # ═══ View Results ═══
    with tab_results:
        subs = client.list_submissions(user_id=client.user_id)
        sid = st.session_state.get("latest_sid", "")
        if subs:
            labels = []
            for s in reversed(subs[-10:]):
                short = s["submission_id"][:8]
                sts = s.get("status", "?")
                if sts == "success":
                    sc = s.get("score", 0)
                    labels.append(f"{short}... [{sts}] {sc}pts")
                else:
                    labels.append(f"{short}... [{sts}]")
            chosen = st.selectbox("Recent Submissions", labels)
            idx = labels.index(chosen)
            sid = list(reversed(subs[-10:]))[idx]["submission_id"]

        sid = st.text_input("Submission ID", value=sid)
        if st.button("Check Result", type="primary") and sid:
            with st.spinner("Fetching..."):
                result = client.get_submission_log(sid)
            if result:
                st.metric("Score", f"{result.get('score',0)} / {result.get('counts',0)}")
                sub_code = result.get("code", "")
                if sub_code:
                    with st.expander("Submitted Code", expanded=False):
                        st.code(sub_code, language="python")
                for d in result.get("details", []):
                    tid = d.get("id", "?")
                    tres = d.get("result", "UNK")
                    t = d.get("time", 0)
                    m = d.get("memory", 0)
                    icon_map = {"AC": ":green[AC]", "WA": ":red[WA]",
                                "TLE": ":orange[TLE]", "MLE": ":orange[MLE]"}
                    icon = icon_map.get(tres, f":gray[{tres}]")
                    st.markdown(f"Case #{tid}: {icon}  ({t}s, {m}KB)")
                if not result.get("details"):
                    st.info("Judging in progress...")
            else:
                st.warning("Submission not found or permission denied.")

    # ═══ Admin Panel ═══
    if client.is_admin and tab_admin:
        with tab_admin:
            st.subheader("Admin Panel")
            admin_mode = st.radio("",
                ["Add Problem", "Register Language", "Manage Users"],
                horizontal=True, label_visibility="collapsed")

            # Add Problem
            if admin_mode == "Add Problem":
                jm = st.selectbox("Judge Mode",
                    ["standard", "strict", "spj"])
                spj_file = None
                if jm == "spj":
                    spj_file = st.file_uploader(
                        "Upload SPJ Script",
                        type=["py","cpp","c","java","js","sh"])
                with st.form("add_problem"):
                    pid = st.text_input("Problem ID")
                    title = st.text_input("Title")
                    desc = st.text_area("Description", height=120)
                    inp = st.text_input("Input Description")
                    out = st.text_input("Output Description")
                    cons = st.text_input("Constraints")
                    tl = st.number_input("Time Limit (s)", 0.1, 60.0, 1.0, 0.1)
                    ml = st.number_input("Memory Limit (MB)", 16, 1024, 128, 16)
                    si = st.text_area("Sample Input")
                    so = st.text_area("Sample Output")
                    ti = st.text_area("Test Input")
                    to = st.text_area("Test Output")
                    st.markdown("---")
                    st.markdown("**Optional Fields**")
                    hint = st.text_area("Hint (optional)", height=80)
                    source = st.text_input("Source (optional)")
                    author = st.text_input("Author (optional)")
                    difficulty = st.text_input("Difficulty (optional)")
                    tags_str = st.text_input("Tags (optional, comma-separated)")
                    if st.form_submit_button("Create", type="primary",
                             use_container_width=True):
                        samples = [{"input":si,"output":so}] if si and so else []
                        tests = [{"input":ti,"output":to}] if ti and to else []
                        tags = [t.strip() for t in tags_str.split(",") if t.strip()] if tags_str else []
                        data, err = client.add_problem({
                            "id":pid,"title":title,"description":desc,
                            "input_description":inp,"output_description":out,
                            "samples":samples,"constraints":cons,
                            "testcases":tests,"judge_mode":jm,
                            "time_limit":tl,"memory_limit":ml,
                            "hint":hint or "","source":source or "",
                            "author":author or "","difficulty":difficulty or "",
                        "tags":tags,
                        })
                        spj_ok = ""
                        if data and spj_file:
                            spj_file.seek(0)
                            spj_data, spj_err = client.upload_spj_fileobj(pid, spj_file.name, spj_file)
                            spj_ok = " + SPJ uploaded" if spj_data else " (SPJ upload failed)"
                        if data:
                            st.success(f"Created {pid}!{spj_ok}")
                        else:
                            st.error(err)

            # Register Language
            elif admin_mode == "Register Language":
                with st.form("add_lang"):
                    ln = st.text_input("Name")
                    le = st.text_input("Extension (e.g. .cpp)")
                    rc = st.text_input("Run Command")
                    cc = st.text_input("Compile Command")
                    lt = st.number_input("Time Limit (s)", 0.1, 60.0, 1.0, 0.1)
                    lm = st.number_input("Memory Limit (MB)", 16, 1024, 128, 16)
                    if st.form_submit_button("Register", type="primary",
                             use_container_width=True):
                        if not ln or not le or not rc:
                            st.error("Name, extension, and run cmd required.")
                        else:
                            data, err = client.register_language({
                                "name":ln,"file_ext":le,"run_cmd":rc,
                                "compile_cmd":cc or "","time_limit":lt,
                                "memory_limit":lm,
                            })
                            st.success(f"Registered {ln}!") if data else st.error(err)

            # Manage Users
            elif admin_mode == "Manage Users":
                for u in (client.list_users() or []):
                    c1, c2 = st.columns([3, 2])
                    uname = u.get("username", "")
                    urole = u.get("role", "user")
                    c1.write(f"{uname} ({urole})")
                    is_self = u.get("user_id") == client.user_id
                    if is_self:
                        c2.write("(yourself)")
                    else:
                        nr = c2.selectbox("Role", ["user","admin","banned"],
                            index=["user","admin","banned"].index(urole),
                            key=f"r_{u.get('user_id', '')}")
                        if nr != urole:
                            client.update_user_role(u.get("user_id", ""), nr)
                            st.rerun()
                    st.divider()


if not client.is_logged_in:
    show_login_page()
else:
    show_main_page()
