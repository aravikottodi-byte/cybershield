"""Folder intake: hash each file before reading, parse CDR CSVs, report rejects."""
import csv, datetime, hashlib, os
from db import audit
from datetime import datetime as _dt

REQUIRED = {"caller", "callee", "datetime", "duration"}
ALIASES = {
    "caller": "caller", "a_number": "caller", "calling_number": "caller",
    "callee": "callee", "b_number": "callee", "called_number": "callee",
    "datetime": "datetime", "call_datetime": "datetime", "date_time": "datetime",
    "duration": "duration", "call_duration": "duration",
    "call_type": "call_type", "imei": "imei", "cell_id": "cell_id", "tower_location": "cell_id",
}

def sha256_file(path):
    """Read-only: the file is opened 'rb' and never written."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def find_header(lines):
    for i, line in enumerate(lines):
        cells = [c.strip().lower().replace(" ", "_") for c in next(csv.reader([line]), [])]
        mapped = {ALIASES[c] for c in cells if c in ALIASES}
        if REQUIRED <= mapped:
            return i, cells
    return None, None

def parse_cdr(conn, path, file_id):
    with open(path, "r", encoding="utf-8-sig", errors="replace", newline="") as f:
        lines = f.read().splitlines()
    hi, header = find_header(lines)
    if hi is None:
        return {"kind": "unknown", "status": "rejected: no CDR header found",
                "read": 0, "accepted": 0, "rejected": [], "metadata_lines": len(lines)}
    col = {}
    for idx, c in enumerate(header):
        if c in ALIASES:
            col.setdefault(ALIASES[c], idx)
    out = {"kind": "CDR", "status": "parsed", "read": 0, "accepted": 0,
           "rejected": [], "metadata_lines": hi}
    for lineno in range(hi + 2, len(lines) + 1):  # 1-based line numbers for citations
        line = lines[lineno - 1]
        if not line.strip():
            continue
        out["read"] += 1
        cells = next(csv.reader([line]), [])

        def get(k):
            i = col.get(k)
            return cells[i].strip() if i is not None and i < len(cells) else ""

        caller, callee = get("caller"), get("callee")
        dt_raw, dur = get("datetime"), get("duration")
        try:
            dt = datetime.datetime.fromisoformat(dt_raw)
        except ValueError:
            dt = None
        reason = None
        if not caller:
            reason = "missing caller"
        elif not callee:
            reason = "missing callee"
        elif dt is None:
            reason = f"invalid datetime '{dt_raw}'"
        elif not dur.isdigit():
            reason = f"invalid duration '{dur}'"
        if reason:
            out["rejected"].append({"line": lineno, "reason": reason})
            conn.execute("INSERT INTO rejected_rows(file_id,line_no,reason,raw) VALUES (?,?,?,?)",
                         (file_id, lineno, reason, line))
            continue
        conn.execute("INSERT INTO cdr_rows(file_id,line_no,caller,callee,call_dt,duration,"
                     "call_type,imei,cell_id) VALUES (?,?,?,?,?,?,?,?,?)",
                     (file_id, lineno, caller, callee, dt.isoformat(sep=" "), int(dur),
                      get("call_type"), get("imei"), get("cell_id")))
        out["accepted"] += 1
    conn.commit()
    return out

def ingest_folder(conn, case_id, folder, username):
    results = []
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if not os.path.isfile(path) or not name.lower().endswith(".csv"):
            results.append({"file": name, "status": "skipped (MVP reads CSV only)"})
            continue
        if conn.execute("SELECT id FROM files WHERE case_id=? AND name=?", (case_id, name)).fetchone():
            results.append({"file": name, "status": "already loaded"})
            continue
        digest = sha256_file(path)  # hash BEFORE any processing
        now = datetime.datetime.now().isoformat(timespec="seconds")
        cur = conn.execute("INSERT INTO files(case_id,name,path,sha256,size,first_read,kind,status) "
                           "VALUES (?,?,?,?,?,?,?,?)",
                           (case_id, name, path, digest, os.path.getsize(path), now, "?", "pending"))
        conn.commit()
        file_id = cur.lastrowid
        audit(conn, username, "file_hashed", f"case={case_id} {name} sha256={digest}")
        s = parse_file(conn, path, file_id)
        conn.execute("UPDATE files SET kind=?, status=? WHERE id=?", (s["kind"], s["status"], file_id))
        conn.commit()
        audit(conn, username, "file_parsed",
              f"case={case_id} {name} read={s['read']} accepted={s['accepted']} rejected={len(s['rejected'])}")
        results.append({"file": name, "sha256": digest, **s})
    return results

BANK_ALIASES = {
    "date": "date", "txn_date": "date", "transaction_date": "date", "value_date": "date",
    "narration": "narration", "description": "narration", "remarks": "narration",
    "debit": "debit", "withdrawal": "debit", "dr": "debit",
    "credit": "credit", "deposit": "credit", "cr": "credit",
    "balance": "balance", "counterparty": "counterparty", "beneficiary": "counterparty",
    "payee": "counterparty", "reference": "reference", "utr": "reference", "ref_no": "reference",
}
DATE_FORMATS = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M",
                "%d/%m/%Y", "%d-%m-%Y"]

def _parse_date(raw):
    for fmt in DATE_FORMATS:
        try:
            return _dt.strptime(raw, fmt)
        except ValueError:
            pass
    return None

def _num(raw):
    raw = raw.replace(",", "").strip()
    if raw == "":
        return 0.0
    try:
        return float(raw)
    except ValueError:
        return None

def parse_bank(conn, path, file_id):
    with open(path, "r", encoding="utf-8-sig", errors="replace", newline="") as f:
        lines = f.read().splitlines()
    hi, header = None, None
    for i, line in enumerate(lines):
        cells = [c.strip().lower().replace(" ", "_") for c in next(csv.reader([line]), [])]
        mapped = {BANK_ALIASES[c] for c in cells if c in BANK_ALIASES}
        if "date" in mapped and ({"debit", "credit"} & mapped):
            hi, header = i, cells
            break
    if hi is None:
        return None
    col = {}
    for idx, c in enumerate(header):
        if c in BANK_ALIASES:
            col.setdefault(BANK_ALIASES[c], idx)
    out = {"kind": "BANK", "status": "parsed", "read": 0, "accepted": 0,
           "rejected": [], "metadata_lines": hi}
    for lineno in range(hi + 2, len(lines) + 1):
        line = lines[lineno - 1]
        if not line.strip():
            continue
        out["read"] += 1
        cells = next(csv.reader([line]), [])
        def get(k):
            i = col.get(k)
            return cells[i].strip() if i is not None and i < len(cells) else ""
        dt = _parse_date(get("date"))
        debit, credit, balance = _num(get("debit")), _num(get("credit")), _num(get("balance"))
        reason = None
        if dt is None:
            reason = f"invalid date '{get('date')}'"
        elif debit is None or credit is None or balance is None:
            reason = "invalid amount"
        elif debit == 0 and credit == 0:
            reason = "no debit or credit amount"
        if reason:
            out["rejected"].append({"line": lineno, "reason": reason})
            conn.execute("INSERT INTO rejected_rows(file_id,line_no,reason,raw) VALUES (?,?,?,?)",
                         (file_id, lineno, reason, line))
            continue
        conn.execute("INSERT INTO bank_rows(file_id,line_no,txn_dt,narration,debit,credit,balance,"
                     "counterparty,reference) VALUES (?,?,?,?,?,?,?,?,?)",
                     (file_id, lineno, dt.isoformat(sep=" "), get("narration"), debit, credit,
                      balance, get("counterparty"), get("reference")))
        out["accepted"] += 1
    conn.commit()
    return out

def parse_file(conn, path, file_id):
    """Route a CSV to the CDR parser, then the bank parser, else report it as unknown."""
    with open(path, "r", encoding="utf-8-sig", errors="replace", newline="") as f:
        lines = f.read().splitlines()
    if find_header(lines)[0] is not None:
        return parse_cdr(conn, path, file_id)
    bank = parse_bank(conn, path, file_id)
    if bank is not None:
        return bank
    return {"kind": "unknown", "status": "skipped: not a recognised CDR or bank format",
            "read": 0, "accepted": 0, "rejected": [], "metadata_lines": len(lines)}
