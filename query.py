"""Answers come from database queries only. Every answer cites file and row."""
import re
from collections import Counter
from law import TRIGGER, advise
from cross_case import links_for_case, format_links
from analysis import rapid_credit_then_debit, format_hits

NUM = re.compile(r"\+?\d{7,15}")
NIGHT = {0, 1, 2, 3, 4}

def _cite(r):
    return {"file": r["fname"], "row": r["line_no"], "sha256": r["fsha"][:12]}

def _rows_for(conn, case_id, number):
    return conn.execute(
        "SELECT c.*, f.name AS fname, f.sha256 AS fsha FROM cdr_rows c "
        "JOIN files f ON f.id=c.file_id WHERE f.case_id=? AND (c.caller=? OR c.callee=?) "
        "ORDER BY c.call_dt", (case_id, number, number)).fetchall()

def _reply(text, rows):
    return {"answer": text, "citations": [_cite(r) for r in rows[:5]]}

def answer(conn, case_id, question):
    loaded = conn.execute("SELECT COUNT(*) FROM cdr_rows c JOIN files f ON f.id=c.file_id "
                          "WHERE f.case_id=?", (case_id,)).fetchone()[0]
    if re.search(r"\b(linked|link|links|other cases?|connected|same number)\b", question.lower()):
        owner = conn.execute("SELECT owner FROM cases WHERE id=?", (case_id,)).fetchone()[0]
        links = links_for_case(conn, case_id, owner)
        return {"answer": format_links(links), "citations": []}
    if re.search(r"\b(rapid|credit|debit|bank|transfer|transfers)\b", question.lower()):
        hits = rapid_credit_then_debit(conn, case_id)
        cites = [{"file": c["fname"], "row": c["line_no"], "sha256": ""} for c, _ in hits] + \
                [{"file": d["fname"], "row": d["line_no"], "sha256": ""} for _, d in hits]
        return {"answer": format_hits(hits), "citations": cites[:5]}
    if TRIGGER.search(question):
        facts = f"{loaded} CDR records loaded for this case"
        return {"answer": advise(question, facts), "citations": []}
    if loaded == 0:
        return {"answer": "No CDR records are loaded for this case yet.", "citations": []}
    q = question.lower()
    m = NUM.search(question)
    if not m:
        return {"answer": "I can't answer that from the stored records. Include a phone number "
                          "from the case, for example: 'How many calls involved 9000000001?'",
                "citations": []}
    num = m.group(0)
    rows = _rows_for(conn, case_id, num)
    if not rows:
        return {"answer": f"The records do not contain any calls involving {num}.", "citations": []}
    if "night" in q or "late" in q:
        hits = [r for r in rows if int(r["call_dt"][11:13]) in NIGHT]
        return _reply(f"{len(hits)} of {len(rows)} calls involving {num} were between "
                      f"00:00 and 04:59.", hits)
    if "top" in q or "frequent" in q or "most" in q:
        other = lambda r: r["callee"] if r["caller"] == num else r["caller"]
        top = Counter(other(r) for r in rows).most_common(5)
        text = f"Most frequent contacts of {num}: " + "; ".join(f"{n} ({c} calls)" for n, c in top)
        best = top[0][0]
        return _reply(text, [r for r in rows if other(r) == best])
    if "first" in q:
        return _reply(f"The first call involving {num} was at {rows[0]['call_dt']}.", rows[:1])
    if "last" in q:
        return _reply(f"The last call involving {num} was at {rows[-1]['call_dt']}.", rows[-1:])
    if "how many" in q or "count" in q or "number of" in q:
        return _reply(f"{len(rows)} call records involve {num}.", rows)
    return {"answer": f"I can't answer that from the stored records. I can count calls involving {num}, "
                      "find night calls (00:00 to 04:59), list top contacts, or give the first and last call.",
            "citations": []}
