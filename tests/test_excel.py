"""Recalculate the exported workbook in LibreOffice and reconcile to the Python engine."""
import shutil
import subprocess
import tempfile
from dataclasses import replace
from pathlib import Path

import pytest
from openpyxl import load_workbook

from lbo.engine import Assumptions, run_lbo, linear_path, sensitivity
from lbo.excel_export import export_excel

pytestmark = pytest.mark.skipif(shutil.which("soffice") is None, reason="LibreOffice not installed")


def recalc(xlsx_bytes: bytes):
    d = Path(tempfile.mkdtemp())
    src = d / "in.xlsx"
    src.write_bytes(xlsx_bytes)
    out = d / "out"
    subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", str(out), str(src)],
                   check=True, capture_output=True, timeout=120)
    return load_workbook(out / "in.xlsx", data_only=True)


def make(**kw):
    base = dict(
        revenue0=1850.0, ebitda0=370.0,
        growth=linear_path(0.08, 0.03), margin=linear_path(0.20, 0.235),
        da_pct=0.035, capex_pct=0.045, nwc_pct=0.12, tax_rate=0.27,
        entry_ev=3330.0, txn_fee_pct=0.015, fin_fee_pct=0.025, min_cash=40.0,
        total_leverage=5.5, senior_pct=0.6, senior_rate=0.095, sub_rate=0.125,
        senior_amort_pct=0.01, sweep_pct=0.9, exit_multiple=10.5, hold_years=5,
    )
    base.update(kw)
    return Assumptions(**base)


@pytest.mark.parametrize("kw", [
    {}, {"hold_years": 7, "exit_multiple": 12.0}, {"total_leverage": 3.0, "sweep_pct": 1.0},
    {"total_leverage": 7.0, "margin": linear_path(0.12, 0.14)},
])
def test_excel_matches_engine(kw):
    a = make(**kw)
    r = run_lbo(a)
    wb = recalc(export_excel(a, "T"))
    rt, lb = wb["Returns"], wb["LBO"]
    assert rt["B6"].value == pytest.approx(r.sponsor_equity, rel=1e-9)
    assert rt["B21"].value == pytest.approx(r.exit_equity, rel=1e-9)
    assert rt["B23"].value == pytest.approx(r.moic, rel=1e-9)
    assert rt["B24"].value == pytest.approx(r.irr, rel=1e-9)
    assert rt["B33"].value == pytest.approx(0, abs=1e-6)
    # every year of the debt schedule
    for t in range(1, 11):
        assert lb.cell(21, 2 + t).value == pytest.approx(r.schedule.loc["Senior debt (end)", t], rel=1e-9, abs=1e-9)
        assert lb.cell(24, 2 + t).value == pytest.approx(r.schedule.loc["Cash (end)", t], rel=1e-9, abs=1e-9)
        assert lb.cell(6, 2 + t).value == pytest.approx(r.schedule.loc["EBITDA", t], rel=1e-9)
    # live IRR grid centre cell (middle multiple, 5-year hold) equals engine at hold=5
    r5 = run_lbo(replace(a, hold_years=5))
    assert rt["D40"].value == pytest.approx(r5.irr, rel=1e-9)


def test_static_grid_sheet_written():
    a = make()
    g = sensitivity(a, "exit_multiple", [9, 10, 11], "total_leverage", [4, 5, 6], "irr")
    wb = recalc(export_excel(a, "T", static_grids={"IRR": (g, "0.0%", "exit multiple", "leverage")}))
    assert "Sensitivity (static)" in wb.sheetnames
