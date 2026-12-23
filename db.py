"""Database schema, login, and the append-only hash-chained audit log."""
import hashlib, secrets, socket, sqlite3, datetime, os
try:
    import bcrypt
except ImportError:
    bcrypt = None  # fallback below; install bcrypt for the real thing

DB_PATH = os.environ.get("CASE_DB", "case_system.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE,
  pw_hash BLOB, role TEXT CHECK(role IN ('IO','ADMIN')));
CREATE TABLE IF NOT EXISTS cases(id INTEGER PRIMARY KEY, crime_no TEXT, description TEXT,
  owner TEXT, folder TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS files(id INTEGER PRIMARY KEY, case_id INTEGER, name TEXT,
  path TEXT, sha256 TEXT, size INTEGER, first_read TEXT, kind TEXT, status TEXT);
CREATE TABLE IF NOT EXISTS cdr_rows(id INTEGER PRIMARY KEY, file_id INTEGER, line_no INTEGER,
  caller TEXT, callee TEXT, call_dt TEXT, duration INTEGER, call_type TEXT, imei TEXT, cell_id TEXT);
CREATE TABLE IF NOT EXISTS bank_rows(id INTEGER PRIMARY KEY, file_id INTEGER, line_no INTEGER,
  txn_dt TEXT, narration TEXT, debit REAL, credit REAL, balance REAL, counterparty TEXT, reference TEXT);
CREATE TABLE IF NOT EXISTS rejected_rows(id INTEGER PRIMARY KEY, file_id INTEGER,
  line_no INTEGER, reason TEXT, raw TEXT);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, ts TEXT, username TEXT, computer TEXT,
  action TEXT, detail TEXT, prev_hash TEXT, entry_hash TEXT);
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit
BEGIN SELECT RAISE(ABORT, 'audit log is append-only'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit
BEGIN SELECT RAISE(ABORT, 'audit log is append-only'); END;
"""

def connect(path=DB_PATH):
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn

def audit(conn, username, action, detail=""):
    """Append one entry. Each entry hashes the previous one, so edits are detectable."""
    ts = datetime.datetime.now().isoformat(timespec="seconds")
    host = socket.gethostname()
    row = conn.execute("SELECT entry_hash FROM audit ORDER BY id DESC LIMIT 1").fetchone()
    prev = row[0] if row else "GENESIS"
    entry = hashlib.sha256("|".join([prev, ts, username, host, action, detail]).encode()).hexdigest()
    conn.execute("INSERT INTO audit(ts,username,computer,action,detail,prev_hash,entry_hash) "
                 "VALUES (?,?,?,?,?,?,?)", (ts, username, host, action, detail, prev, entry))
    conn.commit()

def verify_chain(conn):
    prev = "GENESIS"
    for r in conn.execute("SELECT * FROM audit ORDER BY id"):
        expect = hashlib.sha256("|".join([prev, r["ts"], r["username"], r["computer"],
                                          r["action"], r["detail"]]).encode()).hexdigest()
        if r["prev_hash"] != prev or r["entry_hash"] != expect:
            return False, r["id"]
        prev = r["entry_hash"]
    return True, None

def _hash_pw(pw):
    if bcrypt:
        return bcrypt.hashpw(pw.encode(), bcrypt.gensalt())
    salt = secrets.token_bytes(16)  # weaker fallback, used only if bcrypt is missing
    return b"pbkdf2$" + salt + hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 200000)

def _check_pw(pw, stored):
    if stored.startswith(b"pbkdf2$"):
        salt = stored[7:23]
        return secrets.compare_digest(stored[23:],
                hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 200000))
    return bcrypt.checkpw(pw.encode(), stored)

def create_user(conn, username, password, role):
    conn.execute("INSERT OR IGNORE INTO users(username,pw_hash,role) VALUES (?,?,?)",
                 (username, _hash_pw(password), role))
    conn.commit()

def check_login(conn, username, password):
    r = conn.execute("SELECT pw_hash, role FROM users WHERE username=?", (username,)).fetchone()
    if r and _check_pw(password, bytes(r["pw_hash"])):
        return r["role"]
    return None
