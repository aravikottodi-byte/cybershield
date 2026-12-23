"""Streamlit front end. Runs locally; makes no network calls."""
import os
import pandas as pd
import streamlit as st
from db import connect, audit, create_user, check_login, verify_chain
from ingest import ingest_folder
from query import answer

st.set_page_config(page_title="Case Chat MVP", layout="wide")
conn = connect()

if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
    create_user(conn, "io1", "io-demo-pass", "IO")
    create_user(conn, "admin", "admin-demo-pass", "ADMIN")
    audit(conn, "system", "seed_users", "demo users created; change passwords before real use")

if "session" not in st.session_state:
    st.session_state.session = None
    st.session_state.history = {}

if st.session_state.session is None:
    st.title("Investigation Chat: Login")
    with st.form("login"):
        u = st.text_input("Username")
        p = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in")
    if submitted:
        role = check_login(conn, u, p)
        if role:
            st.session_state.session = {"user": u, "role": role}
            audit(conn, u, "login", "success")
            st.rerun()
        audit(conn, u or "(blank)", "login", "failed")
        st.error("Invalid username or password.")
    st.stop()

user, role = st.session_state.session["user"], st.session_state.session["role"]
st.sidebar.write(f"Signed in as **{user}** ({role})")
if st.sidebar.button("Log out"):
    audit(conn, user, "logout", "")
    st.session_state.session = None
    st.rerun()

# FR-1.3: Administrators cannot use the chat, parse files or generate documents.
pages = ["Audit log"] if role == "ADMIN" else ["Cases", "Chat"]
page = st.sidebar.radio("Page", pages)

def pick_case():
    cases = conn.execute("SELECT id, crime_no, folder FROM cases WHERE owner=?", (user,)).fetchall()
    if not cases:
        st.info("No cases yet. Create one on the Cases page.")
        return None
    opts = [dict(c) for c in cases]
    chosen = st.selectbox("Case", opts, format_func=lambda c: f"{c['crime_no']}  ({c['folder']})")
    return chosen["id"]

if page == "Cases":
    st.header("Cases")
    with st.form("new_case"):
        crime_no = st.text_input("Crime number")
        description = st.text_input("Description")
        folder = st.text_input("Folder path holding the case CSV files")
        if st.form_submit_button("Create case"):
            if not crime_no or not os.path.isdir(folder):
                st.error("Enter a crime number and an existing folder path.")
            else:
                conn.execute("INSERT INTO cases(crime_no,description,owner,folder,created) "
                             "VALUES (?,?,?,?,datetime('now'))", (crime_no, description, user, folder))
                conn.commit()
                audit(conn, user, "case_created", f"{crime_no} folder={folder}")
                st.success("Case created.")
    case_id = pick_case()
    if case_id:
        folder = conn.execute("SELECT folder FROM cases WHERE id=?", (case_id,)).fetchone()[0]
        if st.button("Scan and load folder"):
            for s in ingest_folder(conn, case_id, folder, user):
                st.markdown(f"**{s['file']}**: {s.get('status', 'parsed')}")
                if "sha256" in s:
                    st.caption(f"SHA-256: {s['sha256']}")
                    st.write(f"Rows read: {s['read']} | accepted: {s['accepted']} | rejected: {len(s['rejected'])}")
                    if s["rejected"]:
                        st.dataframe(pd.DataFrame(s["rejected"]))
        files = pd.read_sql_query("SELECT name, kind, status, sha256, first_read FROM files "
                                  "WHERE case_id=?", conn, params=(case_id,))
        st.subheader("Loaded files")
        st.dataframe(files, use_container_width=True)

elif page == "Chat":
    st.header("Chat")
    case_id = pick_case()
    if case_id:
        history = st.session_state.history.setdefault(case_id, [])
        for q, res in history:
            st.chat_message("user").write(q)
            st.chat_message("assistant").write(res["answer"])
            for c in res["citations"]:
                st.caption(f"Source: {c['file']}, row {c['row']} (SHA-256 {c['sha256']}...)")
        q = st.chat_input("Ask about this case")
        if q:
            res = answer(conn, case_id, q)
            audit(conn, user, "chat_query", f"case={case_id} q={q!r} cited={len(res['citations'])}")
            history.append((q, res))
            st.rerun()

elif page == "Audit log":
    st.header("Audit log")
    ok, bad = verify_chain(conn)
    if ok:
        st.success("Hash chain intact: no entry has been altered.")
    else:
        st.error(f"Hash chain broken at entry {bad}.")
    log = pd.read_sql_query("SELECT * FROM audit ORDER BY id DESC LIMIT 500", conn)
    st.dataframe(log, use_container_width=True)
    st.download_button("Export audit log (CSV)", log.to_csv(index=False), "audit_log.csv")
    audit(conn, user, "audit_viewed", "")
