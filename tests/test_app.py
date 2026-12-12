"""Smoke-test the Streamlit UI headlessly (manual-entry mode, no network)."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def fresh():
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    return at


def test_landing_without_company_has_no_exception():
    at = fresh()
    assert not at.exception
    assert any("Load financials" in i.value for i in at.info)


def test_manual_mode_runs_and_responds_to_sliders():
    at = fresh()
    at.sidebar.radio[0].set_value("Manual entry").run()
    assert not at.exception, at.exception
    irr_before = at.metric[0].value
    lev = next(s for s in at.sidebar.slider if s.label.startswith("Total leverage"))
    lev.set_value(7.0).run()
    assert not at.exception, at.exception
    assert at.metric[0].value != irr_before


def test_extreme_leverage_shows_clean_error_not_crash():
    at = fresh()
    at.sidebar.radio[0].set_value("Manual entry").run()
    lev = next(s for s in at.sidebar.slider if s.label.startswith("Total leverage"))
    lev.set_value(9.0).run()
    assert not at.exception, at.exception


def test_every_hold_period_runs():
    at = fresh()
    at.sidebar.radio[0].set_value("Manual entry").run()
    for h in (1, 3, 10):
        hp = next(s for s in at.sidebar.slider if s.label.startswith("Hold period"))
        hp.set_value(h).run()
        assert not at.exception, (h, at.exception)
