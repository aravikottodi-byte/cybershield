# Case Chat MVP (Investigation chat, CDR only)

## Setup
    pip install -r requirements.txt
    python generate_sample.py
    streamlit run app.py

Demo logins: `io1` / `io-demo-pass` (Investigating Officer), `admin` / `admin-demo-pass` (Administrator).
Change these before any real use.

## Demo flow
1. Log in as `io1`. On Cases, create a case with folder `sample_data`, then click "Scan and load folder".
2. Note the SHA-256 hashes and the rejected rows (4 deliberately bad rows).
3. On Chat, ask: "How many calls involved 9000000001?", "Night calls involving 9000000001",
   "Top contacts of 9000000001", and "What is the weather on Mars for 9000000001?" (expect a refusal).
4. Log in as `admin` and check that the audit log shows every action and the hash chain is intact.

## Implemented
- Login with hashed passwords (bcrypt). Two roles; Admin cannot use chat or intake.
- Folder intake: SHA-256 on first read, folder opened read-only.
- CDR CSV parsing with metadata lines above the header; rejects are logged with reasons.
- Chat answers from SQL queries only, with file, row and hash citations. Says so when data is missing.
- Audit log: append-only triggers plus a hash chain; the admin page verifies it.

## Not yet implemented (planned)
- XLSX input, IPDR, CAF, bank statements, OCR.
- PostgreSQL (SQLite used for the MVP), chat persistence across restarts.
- Tamil questions, local LLM phrasing, document generation, screen lock.
- Cross-case linking, file read-only enforcement at OS level, a security review.

## Known weaknesses
- Without bcrypt installed, a weaker PBKDF2 fallback is used. Install bcrypt.
- The question parser is keyword-based and handles only the patterns listed above.

## Tests
    pip install pytest
    python -m pytest -q tests/test_pipeline.py     # 18 logic tests (no UI needed)
    python -m pytest -q tests/test_ui.py           # UI tests, needs streamlit; delete case_system.db first

The UI tests were written without being run. Run them once before relying on them.

## Bank statements
Bank CSVs need a header with a date column and debit or credit columns. The parser stores valid rows,
rejects bad ones with reasons, and the chat can report rapid credit-then-debit sequences (FR-8.5).
