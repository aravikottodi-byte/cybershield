"""Advisory legal provisions (India). Shown ONLY when the investigator asks (FR-10.1).
Every suggestion is advisory and must be verified by the Legal Cell (FR-10.2).
Section numbers are a starting point from memory and MUST be checked against the
official text of BNS, BNSS, BSA, IT Act 2000 and PMLA 2002 before use."""
import re

TRIGGER = re.compile(r"\b(law|laws|legal|section|sections|provision|provisions|act)\b", re.I)

RULES = [
    {"label": "Online cheating or investment/job/loan fraud",
     "keywords": ["fraud", "cheat", "scam", "investment", "trading", "job", "loan", "refund", "payment"],
     "provisions": [("BNS s.318", "Cheating and dishonest inducement to deliver property"),
                    ("IT Act s.66D", "Cheating by personation using a computer resource")]},
    {"label": "Impersonation (fake officer, bank or customer-care caller)",
     "keywords": ["impersonat", "pretend", "customer care", "bank officer", "police", "fake id"],
     "provisions": [("BNS s.319", "Cheating by personation"),
                    ("IT Act s.66C", "Identity theft"),
                    ("IT Act s.66D", "Cheating by personation using a computer resource")]},
    {"label": "Unauthorised account access or OTP/password misuse",
     "keywords": ["hack", "unauthori", "otp", "password", "account access"],
     "provisions": [("IT Act s.43", "Penalty for unauthorised access to a computer resource"),
                    ("IT Act s.66", "Computer-related offences")]},
    {"label": "Forged documents or fake certificates",
     "keywords": ["forg", "fake document", "fake certificate"],
     "provisions": [("BNS s.336", "Forgery")]},
    {"label": "Group or conspiracy",
     "keywords": ["gang", "conspir", "together", "group"],
     "provisions": [("BNS s.61", "Criminal conspiracy")]},
    {"label": "Movement of proceeds (money trail)",
     "keywords": ["laundering", "laundered", "mule", "proceeds", "withdraw"],
     "provisions": [("PMLA 2002 s.3", "Offence of money laundering"),
                    ("PMLA 2002 s.4", "Punishment for money laundering")]},
    {"label": "Obtaining records and admissibility",
     "keywords": ["records", "cdr", "subscriber", "bank statement", "notice", "produce", "evidence", "certificate"],
     "provisions": [("BNSS s.94", "Summons to produce documents or electronic communications"),
                    ("BSA s.63", "Admissibility of electronic records (certificate)")]},
]

DISCLAIMER = ("ADVISORY ONLY. Not legal advice. Verify every provision with the Legal Cell "
              "and the official text before relying on it. Provisions are listed for the "
              "facts shown, not as a finding of guilt.")
import json

SEED_PROVISIONS = [
    ("CENTRAL", "BNS 2023", "s.318", "Cheating and dishonest inducement",
     "Cheating and dishonest inducement to deliver property", "2024-07-01", "Partially verified"),
    ("CENTRAL", "BNS 2023", "s.319", "Cheating by personation",
     "Cheating by personation", "2024-07-01", "Partially verified"),
    ("CENTRAL", "BNS 2023", "s.336", "Forgery",
     "Making a false document or electronic record", "2024-07-01", "Partially verified"),
    ("CENTRAL", "BNS 2023", "s.61", "Criminal conspiracy",
     "Agreement between two or more persons to commit an offence", "2024-07-01", "Partially verified"),
    ("CENTRAL", "IT Act 2000", "s.43", "Penalty for unauthorised access",
     "Unauthorised access or download from computer system", "2000-10-17", "Partially verified"),
    ("CENTRAL", "IT Act 2000", "s.66", "Computer-related offences",
     "Dishonest or fraudulent acts under section 43", "2000-10-17", "Partially verified"),
    ("CENTRAL", "IT Act 2000", "s.66C", "Identity theft",
     "Fraudulent use of password, digital signature, or unique ID", "2008-10-27", "Partially verified"),
    ("CENTRAL", "IT Act 2000", "s.66D", "Cheating by personation by computer resource",
     "Cheating by personation using a computer resource", "2008-10-27", "Partially verified"),
    ("CENTRAL", "PMLA 2002", "s.3", "Offence of money laundering",
     "Involvement in proceeds of crime (scheduled-offence nexus required)", "2005-07-01", "Potentially applicable"),
    ("CENTRAL", "PMLA 2002", "s.4", "Punishment for money laundering",
     "Punishment for money laundering", "2005-07-01", "Potentially applicable"),
    ("CENTRAL", "BNSS 2023", "s.94", "Summons to produce documents",
     "Production of documents or electronic communications", "2024-07-01", "Partially verified"),
    ("CENTRAL", "BSA 2023", "s.63", "Admissibility of electronic records",
     "Certificate requirement for electronic evidence", "2024-07-01", "Partially verified"),
]

SEED_RULES = [
    ("cheating_fraud", "Online cheating or investment/job/loan fraud",
     json.dumps([r"\bfraud\w*", r"\bcheat\w*", r"\bscam\w*", r"\binvestment\b", r"\bloan\b"]),
     "Deception and delivery of property/funds",
     "Verify inducement, payment trail, and chat/call records.",
     [("CENTRAL", "BNS 2023", "s.318", "PRIMARY"), ("CENTRAL", "IT Act 2000", "s.66D", "SUPPORTING")]),
    ("impersonation", "Impersonation (fake officer, bank, or caller)",
     json.dumps([r"\bimpersonat\w*", r"\bpretend\w*", r"\bcustomer\s+care\b", r"\bbank\s+officer\b", r"\bpolice\b"]),
     "False representation of identity",
     "Link caller/handle/ID to impersonated entity.",
     [("CENTRAL", "BNS 2023", "s.319", "PRIMARY"), ("CENTRAL", "IT Act 2000", "s.66C", "SUPPORTING"), ("CENTRAL", "IT Act 2000", "s.66D", "SUPPORTING")]),
    ("pmla_trail", "Movement of proceeds (nexus required)",
     json.dumps([r"\blaunder\w*", r"\bmule\b", r"\bproceeds\s+of\s+crime\b"]),
     "Scheduled offence + proceeds-of-crime nexus",
     "Rapid transfers or withdrawals alone do not prove PMLA.",
     [("CENTRAL", "PMLA 2002", "s.3", "CAUTION"), ("CENTRAL", "PMLA 2002", "s.4", "CAUTION")]),
    ("records_admissibility", "Obtaining records and admissibility",
     json.dumps([r"\brecords\b", r"\bcdr\b", r"\bbank\s+statement\w*", r"\bnotice\b", r"\bcertificate\b"]),
     "Applicable procedural regime for date of offence/inquiry",
     "Confirm BNSS/BSA vs. transitional CrPC/IEA applicability.",
     [("CENTRAL", "BNSS 2023", "s.94", "PROCEDURE"), ("CENTRAL", "BSA 2023", "s.63", "PROCEDURE")]),
]

def seed_legal_registry(conn: sqlite3.Connection) -> None:
    for j, act, sec, title, summary, eff, status in SEED_PROVISIONS:
        conn.execute(
            """INSERT OR IGNORE INTO legal_provisions
               (jurisdiction, act_name, section_ref, title, summary, effective_from, status_label)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (j, act, sec, title, summary, eff, status),
        )
    for key, label, pat, nexus, note, links in SEED_RULES:
        conn.execute(
            """INSERT OR IGNORE INTO legal_rules
               (rule_key, label, trigger_pattern, requires_nexus, missing_elements_note)
               VALUES (?, ?, ?, ?, ?)""",
            (key, label, pat, nexus, note),
        )
        rule_id = conn.execute("SELECT id FROM legal_rules WHERE rule_key=?", (key,)).fetchone()[0]
        for j, act, sec, role in links:
            prov = conn.execute(
                """SELECT id FROM legal_provisions
                   WHERE jurisdiction=? AND act_name=? AND section_ref=? AND effective_from='2024-07-01'
                   OR (jurisdiction=? AND act_name=? AND section_ref=?)
                   ORDER BY id LIMIT 1""",
                (j, act, sec, j, act, sec),
            ).fetchone()
            if prov:
                conn.execute(
                    """INSERT OR IGNORE INTO legal_rule_provisions
                       (rule_id, provision_id, applicability_role) VALUES (?, ?, ?)""",
                    (rule_id, prov[0], role),
                )
    conn.commit()
def advise(question, case_facts):
    q = question.lower()
    matched = [r for r in RULES if any(k in q for k in r["keywords"])]
    if not matched:
        return ("No provision matched. Ask about a specific offence or procedure, for example "
                "'Which sections apply to a fake investment scam?'. " + DISCLAIMER)
    lines = [f"Case facts used: {case_facts}"]
    for r in matched:
        lines.append(f"{r['label']}:")
        lines += [f"  - {sec}: {desc}" for sec, desc in r["provisions"]]
    lines.append(DISCLAIMER)
    return "\n".join(lines)
def advise_from_db(conn: sqlite3.Connection, question: str, case_facts: str) -> str:
    rows = conn.execute(
        """
        SELECT
            r.rule_key,
            r.label,
            r.trigger_pattern,
            r.requires_nexus,
            r.missing_elements_note,
            p.act_name,
            p.section_ref,
            p.title,
            p.status_label,
            lrp.applicability_role
        FROM legal_rules r
        LEFT JOIN legal_rule_provisions lrp ON lrp.rule_id = r.id
        LEFT JOIN legal_provisions p ON p.id = lrp.provision_id
        ORDER BY r.id, lrp.applicability_role, p.id
        """
    ).fetchall()

    if not rows:
        return advise(question, case_facts)

    rules_map = {}
    for key, label, pat_json, nexus, note, act, sec, title, status, role in rows:
        entry = rules_map.setdefault(
            key,
            {
                "label": label,
                "patterns": json.loads(pat_json) if pat_json else [],
                "nexus": nexus,
                "note": note,
                "provisions": [],
            },
        )
        if act and sec:
            entry["provisions"].append((role or "LINKED", f"{act} {sec}", title or "", status or ""))

    matched = []
    for entry in rules_map.values():
        if any(re.search(pat, question, re.I) for pat in entry["patterns"]):
            matched.append(entry)

    if not matched:
        return (
            "No provision matched. Ask about a specific offence or procedure, for example "
            "'Which sections apply to a fake investment scam?'. "
            + DISCLAIMER
        )

    lines = [f"Case facts used: {case_facts}"]
    for m in matched:
        lines.append(f"{m['label']}:")
        for role, ref, title, status in m["provisions"]:
            lines.append(f"  - [{role}] {ref}: {title} ({status})")
        if m["nexus"]:
            lines.append(f"  - Nexus check: {m['nexus']}")
        if m["note"]:
            lines.append(f"  - Missing elements: {m['note']}")
    lines.append(DISCLAIMER)
    return "\n".join(lines)
