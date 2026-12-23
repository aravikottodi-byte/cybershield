CREATE TABLE IF NOT EXISTS legal_provisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jurisdiction TEXT NOT NULL CHECK (jurisdiction IN ('CENTRAL', 'TN', 'KERALA')),
    act_name TEXT NOT NULL,
    section_ref TEXT NOT NULL,
    title TEXT NOT NULL,
    summary TEXT NOT NULL,
    effective_from TEXT,
    effective_to TEXT,
    status_label TEXT NOT NULL CHECK (status_label IN (
        'Verified', 'Partially verified', 'Potentially applicable', 'Superseded', 'Unverified'
    )),
    source_url TEXT,
    verified_on TEXT,
    verified_by TEXT,
    notes TEXT,
    UNIQUE (jurisdiction, act_name, section_ref, effective_from)
);

CREATE TABLE IF NOT EXISTS legal_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_key TEXT NOT NULL UNIQUE,
    label TEXT NOT NULL,
    trigger_pattern TEXT NOT NULL,
    requires_nexus TEXT,
    missing_elements_note TEXT NOT NULL,
    advisory_only INTEGER NOT NULL DEFAULT 1 CHECK (advisory_only = 1)
);

CREATE TABLE IF NOT EXISTS legal_rule_provisions (
    rule_id INTEGER NOT NULL REFERENCES legal_rules(id) ON DELETE CASCADE,
    provision_id INTEGER NOT NULL REFERENCES legal_provisions(id) ON DELETE CASCADE,
    applicability_role TEXT NOT NULL CHECK (applicability_role IN ('PRIMARY', 'SUPPORTING', 'PROCEDURE', 'CAUTION')),
    PRIMARY KEY (rule_id, provision_id)
);

CREATE INDEX IF NOT EXISTS idx_legal_provisions_lookup
    ON legal_provisions(jurisdiction, act_name, status_label);
