"""Automated tests. Run from the project folder:  python -m pytest -q"""
import csv, hashlib, os, sqlite3, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from db import connect, audit, verify_chain, create_user, check_login
from ingest import ingest_folder, sha256_file
from query import answer
from law import TRIGGER

TARGET = "9000000001"

def write_cdr(path, rows, metadata=True):
    with open(path, "w", newline="", encoding="utf-8") as f:
        if metadata:
            f.write("Operator: TestTel\nSubscriber: 9000000001\n")
        w = csv.writer(f)
        w.writerow(["Caller", "Callee", "Call DateTime", "Duration", "Call Type", "IMEI", "Cell ID"])
        w.writerows(rows)

GOOD = [
    [TARGET, "9000000002", "2026-03-01 02:15:00", "60", "VOICE", "111", "C1"],   # night
    [TARGET, "9000000002", "2026-03-02 10:00:00", "30", "VOICE", "111", "C1"],
    ["9000000003", TARGET, "2026-03-03 14:00:00", "45", "SMS", "222", "C2"],
]
BAD = [
    ["", "9000000004", "2026-03-04 10:00:00", "10", "VOICE", "", "C3"],   # missing caller
    [TARGET, "", "2026-03-04 10:00:00", "10", "VOICE", "", "C3"],         # missing callee
    [TARGET, "9000000005", "31/13/2026 10:00", "10", "VOICE", "", "C3"],  # bad date
    [TARGET, "9000000006", "2026-03-04 10:00:00", "abc", "VOICE", "", "C3"],  # bad duration
]

@pytest.fixture
def env(tmp_path):
    conn = connect(str(tmp_path / "t.db"))
    folder = tmp_path / "case1"; folder.mkdir()
    write_cdr(folder / "cdr.csv", GOOD + BAD)
    conn.execute("INSERT INTO cases(crime_no,owner,folder,created) VALUES ('CR-1','io1',?,'n')", (str(folder),))
    conn.commit()
    return conn, folder

def test_hash_matches_independent_computation(env):
    conn, folder = env
    p = folder / "cdr.csv"
    assert sha256_file(p) == hashlib.sha256(p.read_bytes()).hexdigest()

def test_intake_counts_and_rejects(env):
    conn, folder = env
    s = ingest_folder(conn, 1, str(folder), "io1")[0]
    assert s["read"] == 7 and s["accepted"] == 3 and len(s["rejected"]) == 4
    reasons = " | ".join(r["reason"] for r in s["rejected"])
    assert "missing caller" in reasons and "missing callee" in reasons
    assert "invalid datetime" in reasons and "invalid duration" in reasons

def test_rejected_rows_are_stored_not_dropped(env):
    conn, folder = env
    ingest_folder(conn, 1, str(folder), "io1")
    assert conn.execute("SELECT COUNT(*) FROM rejected_rows").fetchone()[0] == 4

def test_metadata_lines_skipped(env):
    conn, folder = env
    s = ingest_folder(conn, 1, str(folder), "io1")[0]
    assert s["metadata_lines"] == 2

def test_duplicate_file_not_reloaded(env):
    conn, folder = env
    ingest_folder(conn, 1, str(folder), "io1")
    again = ingest_folder(conn, 1, str(folder), "io1")[0]
    assert again["status"] == "already loaded"

def test_count_answer_matches_sql(env):
    conn, folder = env
    ingest_folder(conn, 1, str(folder), "io1")
    expected = conn.execute("SELECT COUNT(*) FROM cdr_rows WHERE caller=? OR callee=?",
                            (TARGET, TARGET)).fetchone()[0]
    assert f"{expected} call records" in answer(conn, 1, f"How many calls involved {TARGET}?")["answer"]

def test_night_answer_and_citation(env):
    conn, folder = env
    ingest_folder(conn, 1, str(folder), "io1")
    r = answer(conn, 1, f"Night calls involving {TARGET}")
    assert "1 of 3" in r["answer"]  # three valid rows involve the target
    assert r["citations"][0]["file"] == "cdr.csv"

def test_missing_data_is_declared_not_guessed(env):
    conn, folder = env
    ingest_folder(conn, 1, str(folder), "io1")
    r = answer(conn, 1, "How many calls involved 1234567890?")
    assert "do not contain" in r["answer"] and r["citations"] == []

def test_unrecognised_question_refused(env):
    conn, folder = env
    ingest_folder(conn, 1, str(folder), "io1")
    r = answer(conn, 1, f"What is the weather on Mars for {TARGET}?")
    assert "can't answer" in r["answer"]

def test_legal_only_on_request(env):
    assert TRIGGER.search("Which sections apply to this fraud?")
    assert not TRIGGER.search("How many calls involved 9000000001?")

def test_legal_answer_is_advisory(env):
    conn, folder = env
    ingest_folder(conn, 1, str(folder), "io1")
    r = answer(conn, 1, "Which sections apply to a fake investment scam?")
    assert "ADVISORY ONLY" in r["answer"]

def test_audit_chain_intact_after_activity(env):
    conn, folder = env
    audit(conn, "io1", "login", "success")
    ingest_folder(conn, 1, str(folder), "io1")
    assert verify_chain(conn) == (True, None)

def test_audit_is_append_only(env):
    conn, folder = env
    audit(conn, "io1", "login", "success")
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("UPDATE audit SET action='nothing'")

def test_tampering_is_detected(env):
    conn, folder = env
    audit(conn, "io1", "login", "success")
    audit(conn, "io1", "chat_query", "q=ok")
    # Simulate an insider who bypasses the trigger and edits a row directly.
    conn.execute("DROP TRIGGER audit_no_update")
    conn.execute("UPDATE audit SET detail='edited' WHERE id=1")
    conn.commit()
    ok, bad = verify_chain(conn)
    assert ok is False and bad == 1

def test_login(env):
    conn, _ = env
    create_user(conn, "tester", "right-pass", "IO")
    assert check_login(conn, "tester", "right-pass") == "IO"
    assert check_login(conn, "tester", "wrong") is None

def test_cross_case_link(env, tmp_path):
    conn, folder = env
    folder2 = tmp_path / "case2"; folder2.mkdir()
    write_cdr(folder2 / "cdr2.csv", [["9000000009", TARGET, "2026-04-01 09:00:00", "20", "VOICE", "111", "C9"]])
    conn.execute("INSERT INTO cases(crime_no,owner,folder,created) VALUES ('CR-2','io1',?,'n')", (str(folder2),))
    conn.commit()
    ingest_folder(conn, 1, str(folder), "io1")
    ingest_folder(conn, 2, str(folder2), "io1")
    r = answer(conn, 1, "Is this number linked to other cases?")
    assert TARGET in r["answer"] and "CR-2" in r["answer"] and "IMEI 111" in r["answer"]

BANK_CSV = [
    "Account: 12345678 (synthetic)",
    "Date,Narration,Debit,Credit,Balance,Counterparty,Reference",
    "10/03/2026 10:00,UPI IN,0,50000,50000,9000000009,UTR1",
    "10/03/2026 15:00,UPI OUT,49500,0,500,9000000008,UTR2",
    "11/03/2026 09:00,SALARY,0,1000,1500,EMPLOYER,UTR3",
    "bad-date,ATM,100,0,1400,,UTR4",
]

def test_bank_statement_parsed_and_routed(env, tmp_path):
    conn, _ = env
    folder = tmp_path / "bank"; folder.mkdir()
    (folder / "bank.csv").write_text("\n".join(BANK_CSV) + "\n", encoding="utf-8")
    conn.execute("INSERT INTO cases(crime_no,owner,folder,created) VALUES ('CR-B','io1',?,'n')", (str(folder),))
    conn.commit()
    s = ingest_folder(conn, 2, str(folder), "io1")[0]
    assert s["kind"] == "BANK" and s["read"] == 4 and s["accepted"] == 3
    assert len(s["rejected"]) == 1 and "invalid date" in s["rejected"][0]["reason"]

def test_rapid_credit_then_debit_found(env, tmp_path):
    conn, _ = env
    folder = tmp_path / "bank2"; folder.mkdir()
    (folder / "bank.csv").write_text("\n".join(BANK_CSV) + "\n", encoding="utf-8")
    conn.execute("INSERT INTO cases(crime_no,owner,folder,created) VALUES ('CR-B','io1',?,'n')", (str(folder),))
    conn.commit()
    ingest_folder(conn, 2, str(folder), "io1")
    from analysis import rapid_credit_then_debit
    hits = rapid_credit_then_debit(conn, 2)
    assert len(hits) == 1
    c, d = hits[0]
    assert c["credit"] == 50000 and d["debit"] == 49500
    r = answer(conn, 2, "Any rapid credit then debit transfers?")
    assert "1 possible rapid" in r["answer"] and r["citations"][0]["row"] == 3
