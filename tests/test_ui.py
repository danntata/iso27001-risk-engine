"""Headless UI smoke tests using Streamlit's AppTest: every page renders without
exceptions against a throwaway database, and the key widgets behave."""
import os
import tempfile

import pytest
from streamlit.testing.v1 import AppTest

os.environ["RISK_ENGINE_DB_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(), "ui.db")

PAGES = [f"../ui/{name}.py" for name in ("dashboard", "assets", "risks", "soa", "method")]


@pytest.mark.parametrize("page", PAGES)
def test_page_renders_without_exception(page):
    at = AppTest.from_file(page, default_timeout=60).run()
    assert not at.exception, at.exception
    assert at.title  # every page has a title


def test_dashboard_kpis():
    at = AppTest.from_file("../ui/dashboard.py", default_timeout=60).run()
    labels = {m.label: m.value for m in at.metric}
    assert labels["Risks in register"] == "20"


def test_risk_form_requires_owner():
    at = AppTest.from_file("../ui/risks.py", default_timeout=60).run()
    at.button[0].click().run()  # "Save risk" with empty owner
    assert any("risk owner is required" in e.value for e in at.error)


def test_soa_page_shows_observations():
    at = AppTest.from_file("../ui/soa.py", default_timeout=60).run()
    assert len(at.warning) == 2  # the two seeded observations (A.7.9, A.7.13)
