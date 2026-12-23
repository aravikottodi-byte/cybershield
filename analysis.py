"""FR-8.5: rapid credit-then-debit sequences. A debit close in amount to an earlier
credit, within a time window. Findings are indicators for the investigator, not conclusions."""
from datetime import datetime

def rapid_credit_then_debit(conn, case_id, window_hours=24, tolerance=0.10):
    rows = conn.execute(
        "SELECT b.*, f.name AS fname FROM bank_rows b JOIN files f ON f.id=b.file_id "
        "WHERE f.case_id=? ORDER BY b.txn_dt", (case_id,)).fetchall()
    credits = [r for r in rows if r["credit"] and r["credit"] > 0]
    debits = [r for r in rows if r["debit"] and r["debit"] > 0]
    hits = []
    for c in credits:
        for d in debits:
            gap = (datetime.fromisoformat(d["txn_dt"]) - datetime.fromisoformat(c["txn_dt"])).total_seconds()
            if 0 <= gap <= window_hours * 3600 and abs(d["debit"] - c["credit"]) <= tolerance * c["credit"]:
                hits.append((c, d))
    return hits

def format_hits(hits):
    if not hits:
        return "No rapid credit-then-debit sequence found in the bank records loaded for this case."
    lines = [f"{len(hits)} possible rapid credit-then-debit sequence(s) (indicators to verify):"]
    for c, d in hits:
        lines.append(f"  credit {c['credit']:.2f} at {c['txn_dt']} ({c['fname']}, row {c['line_no']}) "
                     f"then debit {d['debit']:.2f} at {d['txn_dt']} ({d['fname']}, row {d['line_no']})")
    return "\n".join(lines)
