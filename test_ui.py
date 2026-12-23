"""Headless UI tests using Streamlit's AppTest. Needs streamlit installed.
Run from the project folder:  python -m pytest -q tests/test_ui.py
Uses case_system.db in the project folder; delete it first for a clean run.
NOTE: written in an environment without Streamlit, so these have not been executed yet."""
import pytest

try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest = None

needs_st = pytest.mark.skipif(AppTest is None, reason="streamlit not installed")

@needs_st
def test_login_page_renders_without_exception():
    at = AppTest.from_file("app.py", default_timeout=20).run()
    assert not at.exception
    assert len(at.text_input) >= 2

@needs_st
def test_wrong_password_is_rejected():
    at = AppTest.from_file("app.py", default_timeout=20).run()
    at.text_input[0].input("io1")
    at.text_input[1].input("wrong-password")
    at.button[0].click().run()
    assert not at.exception
    assert any("Invalid" in e.value for e in at.error)

@needs_st
def test_investigator_login_reaches_cases_page():
    at = AppTest.from_file("app.py", default_timeout=20).run()
    at.text_input[0].input("io1")
    at.text_input[1].input("io-demo-pass")
    at.button[0].click().run()
    assert not at.exception
    assert any(h.value == "Cases" for h in at.header)
@needs_st
def test_admin_login_reaches_audit_log_only():
    at = AppTest.from_file("app.py", default_timeout=20).run()
    at.text_input[0].input("admin")
    at.text_input[1].input("admin-demo-pass")
    at.button[0].click().run()
    assert not at.exception
    assert any(h.value == "Audit log" for h in at.header)
    assert any("Hash chain intact" in s.value for s in at.success)
    assert not any(h.value in ("Cases", "Chat") for h in at.header)
