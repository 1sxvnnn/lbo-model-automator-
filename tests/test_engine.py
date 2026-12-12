import math
from dataclasses import replace

import numpy as np
import pytest

from lbo.engine import (Assumptions, run_lbo, sensitivity, apply_scenario,
                        breakeven_exit_multiple, max_entry_multiple_for_irr)


def simple(**kw):
    base = dict(
        revenue0=1000, ebitda0=200, growth=(0.0,) * 10, margin=(0.20,) * 10,
        da_pct=0.04, capex_pct=0.05, nwc_pct=0.0, tax_rate=0.25,
        entry_ev=2000, txn_fee_pct=0.0, fin_fee_pct=0.0, min_cash=0.0,
        total_leverage=5.0, senior_pct=0.6, senior_rate=0.10, sub_rate=0.12,
        senior_amort_pct=0.0, sweep_pct=1.0, exit_multiple=10.0, hold_years=5,
    )
    base.update(kw)
    return Assumptions(**base)


def test_year_one_matches_hand_calc():
    r = run_lbo(simple())
    s = r.schedule
    # hand calc: interest 60 + 48 = 108, EBT 52, tax 13, NI 39, FCF 39+40-50 = 29
    assert s.loc["Total interest", 1] == pytest.approx(108)
    assert s.loc["Taxes", 1] == pytest.approx(13)
    assert s.loc["Free cash flow (pre-debt repayment)", 1] == pytest.approx(29)
    assert s.loc["Senior debt (end)", 1] == pytest.approx(571)
    assert r.sponsor_equity == pytest.approx(1000)


def test_sources_equal_uses():
    r = run_lbo(simple(txn_fee_pct=0.02, fin_fee_pct=0.03, min_cash=50))
    su = r.sources_uses.set_index("Item")["Amount"]
    assert su["Total sources"] == pytest.approx(su["Total uses"])


def test_bridge_reconciles():
    r = run_lbo(simple(growth=(0.06,) * 10, margin=(0.22,) * 10,
                       txn_fee_pct=0.02, fin_fee_pct=0.02, min_cash=30,
                       exit_multiple=11))
    assert r.bridge["Value created"].sum() == pytest.approx(r.exit_equity - r.sponsor_equity)


def test_irr_moic_consistent():
    r = run_lbo(simple(growth=(0.05,) * 10))
    assert (1 + r.irr) ** r.assumptions.hold_years == pytest.approx(r.moic)


def test_more_leverage_raises_irr_in_a_good_deal():
    lo = run_lbo(simple(total_leverage=3, growth=(0.06,) * 10)).irr
    hi = run_lbo(simple(total_leverage=6, growth=(0.06,) * 10)).irr
    assert hi > lo


def test_higher_exit_multiple_raises_irr():
    assert run_lbo(simple(exit_multiple=12)).irr > run_lbo(simple(exit_multiple=9)).irr


def test_debt_never_negative_and_sweep_capped():
    r = run_lbo(simple(growth=(0.15,) * 10, margin=(0.30,) * 10, total_leverage=2))
    assert (r.schedule.loc["Senior debt (end)"] >= -1e-9).all()
    # senior fully repaid -> cash starts building
    assert r.schedule.loc["Cash (end)", 10] > 0


def test_cash_conservation():
    r = run_lbo(simple(growth=(0.05,) * 10, min_cash=25, senior_amort_pct=0.05))
    s = r.schedule
    for t in range(1, 11):
        d_cash = s.loc["Cash (end)", t] - s.loc["Cash (end)", t - 1]
        fcf = s.loc["Free cash flow (pre-debt repayment)", t]
        repay = s.loc["Mandatory amortisation", t] + s.loc["Cash sweep", t]
        assert d_cash == pytest.approx(fcf - repay)


def test_too_much_debt_raises():
    with pytest.raises(ValueError):
        run_lbo(simple(total_leverage=12))


def test_sensitivity_grid_shape_and_monotonic():
    a = simple(growth=(0.05,) * 10)
    g = sensitivity(a, "exit_multiple", [8, 10, 12], "total_leverage", [3, 4, 5], "irr")
    assert g.shape == (3, 3)
    assert (g.diff(axis=1).iloc[:, 1:] > 0).all().all()


def test_breakeven_exit_multiple_hits_target():
    a = simple(growth=(0.05,) * 10)
    m = breakeven_exit_multiple(a, 0.20)
    assert run_lbo(replace(a, exit_multiple=m)).irr == pytest.approx(0.20, abs=1e-9)


def test_max_entry_multiple_hits_target():
    a = simple(growth=(0.06,) * 10, exit_multiple=10)
    m = max_entry_multiple_for_irr(a, 0.20)
    r = run_lbo(replace(a, entry_ev=m * a.ebitda0))
    assert r.irr == pytest.approx(0.20, abs=1e-6)


def test_scenarios_order():
    a = simple(growth=(0.05,) * 10)
    up = run_lbo(apply_scenario(a, "Upside")).irr
    base = run_lbo(apply_scenario(a, "Base")).irr
    down = run_lbo(apply_scenario(a, "Downside")).irr
    assert up > base > down


def test_negative_cash_warns():
    r = run_lbo(simple(margin=(0.08,) * 10, total_leverage=5))
    assert any("negative" in w for w in r.warnings)
