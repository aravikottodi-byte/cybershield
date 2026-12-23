"""FR-2.4: find identifiers (phone numbers, IMEIs) that appear in more than one of
the same investigator's cases. Each link cites the case and source row for every match."""
from collections import defaultdict

def links_for_case(conn, case_id, owner):
    rows = conn.execute(
        "SELECT cs.id AS case_id, cs.crime_no, f.name AS fname, c.line_no, "
        "c.caller, c.callee, c.imei FROM cdr_rows c "
        "JOIN files f ON f.id=c.file_id JOIN cases cs ON cs.id=f.case_id WHERE cs.owner=?",
        (owner,)).fetchall()
    seen = defaultdict(lambda: defaultdict(list))  # (kind, value) -> (case_id, crime_no) -> cites
    for r in rows:
        for kind, value in (("number", r["caller"]), ("number", r["callee"]), ("IMEI", r["imei"])):
            if value:
                seen[(kind, value)][(r["case_id"], r["crime_no"])].append(
                    f"{r['fname']}, row {r['line_no']}")
    links = []
    for (kind, value), cases in seen.items():
        ids = {k[0] for k in cases}
        if case_id in ids and len(ids) > 1:
            links.append({"kind": kind, "value": value,
                          "cases": {k[1]: v[:2] for k, v in cases.items()}})
    return links

def format_links(links):
    if not links:
        return "No identifiers from this case appear in your other cases."
    parts = []
    for l in links:
        where = "; ".join(f"{crime} ({', '.join(cites)})" for crime, cites in l["cases"].items())
        parts.append(f"{l['kind']} {l['value']} also appears in: {where}")
    return "\n".join(parts)
