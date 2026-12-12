"""LBO engine. Pure functions, no UI or data-fetching in here.

Conventions
-----------
* Year 0 is the entry year (last fiscal year / LTM). Years 1..N are projected.
* Interest is charged on the *beginning* balance of each year. That avoids a
  circular reference, and it is exactly what the Excel export does, so the
  Python and Excel models reconcile to the cent.
* Debt: a senior term loan (mandatory amortisation + cash sweep) and a
  subordinated bullet note that is repaid at exit.
* Sponsor equity is the plug:  uses - debt.
* Cash on hand above the minimum cash balance is swept to the senior loan.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Sequence

import numpy as np
import pandas as pd

MAX_YEARS = 10


@dataclass(frozen=True)
class Assumptions:
    # --- base year (entry year) ---
    revenue0: float
    ebitda0: float
    # --- operating projections (length MAX_YEARS each) ---
    growth: tuple = field(default_factory=lambda: (0.05,) * MAX_YEARS)
    margin: tuple = field(default_factory=lambda: (0.20,) * MAX_YEARS)
    da_pct: float = 0.04          # D&A as % of revenue
    capex_pct: float = 0.05       # capex as % of revenue
    nwc_pct: float = 0.10         # change in NWC as % of change in revenue
    tax_rate: float = 0.25
    # --- transaction ---
    entry_ev: float = 0.0
    txn_fee_pct: float = 0.02     # advisory/legal fees, % of EV
    fin_fee_pct: float = 0.02     # financing fees, % of new debt
    min_cash: float = 0.0
    # --- financing ---
    total_leverage: float = 5.0   # total debt / entry EBITDA
    senior_pct: float = 0.65      # share of total debt that is senior
    senior_rate: float = 0.09
    sub_rate: float = 0.12
    senior_amort_pct: float = 0.01   # mandatory amort, % of original senior per year
    sweep_pct: float = 1.00          # share of excess cash swept to senior
    # --- exit ---
    exit_multiple: float = 10.0
    hold_years: int = 5

    # derived helpers -------------------------------------------------
    @property
    def entry_multiple(self) -> float:
        return self.entry_ev / self.ebitda0

    @property
    def senior_debt(self) -> float:
        return self.ebitda0 * self.total_leverage * self.senior_pct

    @property
    def sub_debt(self) -> float:
        return self.ebitda0 * self.total_leverage * (1 - self.senior_pct)

    @property
    def total_debt(self) -> float:
        return self.senior_debt + self.sub_debt


@dataclass
class LBOResult:
    assumptions: Assumptions
    sources_uses: pd.DataFrame
    schedule: pd.DataFrame        # rows = line items, columns = Year 0..N
    sponsor_equity: float
    exit_year: int
    exit_ebitda: float
    exit_ev: float
    exit_net_debt: float
    exit_equity: float
    moic: float
    irr: float
    bridge: pd.DataFrame
    warnings: list

    def summary(self) -> dict:
        return {
            "IRR": self.irr,
            "MOIC": self.moic,
            "Sponsor equity": self.sponsor_equity,
            "Exit equity": self.exit_equity,
            "Entry multiple": self.assumptions.entry_multiple,
        }


# ----------------------------------------------------------------------
# helpers to build operating paths
# ----------------------------------------------------------------------
def linear_path(start: float, end: float, n: int = MAX_YEARS) -> tuple:
    """Straight line from `start` (year 1) to `end` (year n)."""
    return tuple(float(x) for x in np.linspace(start, end, n))


def fade_path(start: float, end: float, by_year: int, n: int = MAX_YEARS) -> tuple:
    """Move linearly from `start` (year 1) to `end` (year `by_year`), then stay flat."""
    by_year = max(1, int(by_year))
    out = []
    for t in range(1, n + 1):
        w = 0.0 if by_year == 1 else min(t - 1, by_year - 1) / (by_year - 1)
        out.append(float(start + (end - start) * w))
    return tuple(out)


SCENARIOS = {
    # (growth shift, margin shift) in absolute percentage points
    "Base": (0.0, 0.0),
    "Upside": (0.02, 0.01),
    "Downside": (-0.03, -0.02),
}


def apply_scenario(a: Assumptions, name: str) -> Assumptions:
    dg, dm = SCENARIOS[name]
    return replace(
        a,
        growth=tuple(g + dg for g in a.growth),
        margin=tuple(m + dm for m in a.margin),
    )


# ----------------------------------------------------------------------
# core model
# ----------------------------------------------------------------------
def sources_and_uses(a: Assumptions) -> tuple[pd.DataFrame, float]:
    fees_txn = a.entry_ev * a.txn_fee_pct
    fees_fin = a.total_debt * a.fin_fee_pct
    uses_total = a.entry_ev + fees_txn + fees_fin + a.min_cash
    sponsor = uses_total - a.total_debt
    if sponsor <= 0:
        raise ValueError(
            "Debt is larger than total uses, so there is no sponsor equity. "
            "Lower leverage or raise the entry price."
        )
    rows = [
        ("Source", "Senior term loan", a.senior_debt),
        ("Source", "Subordinated notes", a.sub_debt),
        ("Source", "Sponsor equity", sponsor),
        ("Source", "Total sources", a.total_debt + sponsor),
        ("Use", "Purchase enterprise value", a.entry_ev),
        ("Use", "Transaction fees", fees_txn),
        ("Use", "Financing fees", fees_fin),
        ("Use", "Minimum cash to balance sheet", a.min_cash),
        ("Use", "Total uses", uses_total),
    ]
    df = pd.DataFrame(rows, columns=["Side", "Item", "Amount"])
    df["% of total"] = df["Amount"] / uses_total
    return df, sponsor


def run_lbo(a: Assumptions) -> LBOResult:
    if not 1 <= a.hold_years <= MAX_YEARS:
        raise ValueError(f"Hold period must be between 1 and {MAX_YEARS} years.")
    if len(a.growth) < MAX_YEARS or len(a.margin) < MAX_YEARS:
        raise ValueError(f"growth and margin need {MAX_YEARS} entries each.")
    if a.ebitda0 <= 0:
        raise ValueError("Entry EBITDA must be positive for an LBO.")

    su, sponsor = sources_and_uses(a)
    n = MAX_YEARS
    cols = list(range(n + 1))
    names = [
        "Revenue", "Growth %", "EBITDA", "EBITDA margin %", "D&A", "EBIT",
        "Interest - senior", "Interest - sub", "Total interest", "EBT", "Taxes",
        "Net income", "Capex", "Change in NWC", "Free cash flow (pre-debt repayment)",
        "Mandatory amortisation", "Cash sweep",
        "Senior debt (end)", "Sub debt (end)", "Total debt (end)", "Cash (end)",
        "Net debt (end)", "Net debt / EBITDA", "Total debt / EBITDA",
        "EBITDA / interest",
    ]
    s = pd.DataFrame(np.nan, index=names, columns=cols, dtype=float)

    s.loc["Revenue", 0] = a.revenue0
    s.loc["EBITDA", 0] = a.ebitda0
    s.loc["EBITDA margin %", 0] = a.ebitda0 / a.revenue0
    s.loc["Senior debt (end)", 0] = a.senior_debt
    s.loc["Sub debt (end)", 0] = a.sub_debt
    s.loc["Total debt (end)", 0] = a.total_debt
    s.loc["Cash (end)", 0] = a.min_cash
    s.loc["Net debt (end)", 0] = a.total_debt - a.min_cash
    s.loc["Net debt / EBITDA", 0] = (a.total_debt - a.min_cash) / a.ebitda0
    s.loc["Total debt / EBITDA", 0] = a.total_debt / a.ebitda0

    warnings: list[str] = []
    senior0 = a.senior_debt

    for t in range(1, n + 1):
        rev_prev = s.loc["Revenue", t - 1]
        rev = rev_prev * (1 + a.growth[t - 1])
        ebitda = rev * a.margin[t - 1]
        da = rev * a.da_pct
        ebit = ebitda - da
        sr_beg = s.loc["Senior debt (end)", t - 1]
        sub_beg = s.loc["Sub debt (end)", t - 1]
        cash_beg = s.loc["Cash (end)", t - 1]

        int_sr = sr_beg * a.senior_rate
        int_sub = sub_beg * a.sub_rate
        interest = int_sr + int_sub
        ebt = ebit - interest
        tax = max(ebt, 0.0) * a.tax_rate
        ni = ebt - tax
        capex = rev * a.capex_pct
        dnwc = (rev - rev_prev) * a.nwc_pct
        fcf = ni + da - capex - dnwc

        mand = min(sr_beg, a.senior_amort_pct * senior0)
        excess = cash_beg + fcf - mand - a.min_cash
        sweep = max(0.0, min(sr_beg - mand, a.sweep_pct * excess))
        sr_end = sr_beg - mand - sweep
        cash_end = cash_beg + fcf - mand - sweep
        tot_debt = sr_end + sub_beg
        net_debt = tot_debt - cash_end

        if cash_end < 0:
            warnings.append(
                f"Year {t}: cash goes negative ({cash_end:,.1f}). "
                "The structure would need a revolver."
            )

        s.loc["Revenue", t] = rev
        s.loc["Growth %", t] = a.growth[t - 1]
        s.loc["EBITDA", t] = ebitda
        s.loc["EBITDA margin %", t] = a.margin[t - 1]
        s.loc["D&A", t] = da
        s.loc["EBIT", t] = ebit
        s.loc["Interest - senior", t] = int_sr
        s.loc["Interest - sub", t] = int_sub
        s.loc["Total interest", t] = interest
        s.loc["EBT", t] = ebt
        s.loc["Taxes", t] = tax
        s.loc["Net income", t] = ni
        s.loc["Capex", t] = capex
        s.loc["Change in NWC", t] = dnwc
        s.loc["Free cash flow (pre-debt repayment)", t] = fcf
        s.loc["Mandatory amortisation", t] = mand
        s.loc["Cash sweep", t] = sweep
        s.loc["Senior debt (end)", t] = sr_end
        s.loc["Sub debt (end)", t] = sub_beg
        s.loc["Total debt (end)", t] = tot_debt
        s.loc["Cash (end)", t] = cash_end
        s.loc["Net debt (end)", t] = net_debt
        s.loc["Net debt / EBITDA", t] = net_debt / ebitda if ebitda > 0 else np.nan
        s.loc["Total debt / EBITDA", t] = tot_debt / ebitda if ebitda > 0 else np.nan
        s.loc["EBITDA / interest", t] = ebitda / interest if interest > 0 else np.nan

    h = a.hold_years
    exit_ebitda = s.loc["EBITDA", h]
    exit_ev = a.exit_multiple * exit_ebitda
    exit_nd = s.loc["Net debt (end)", h]
    exit_eq = exit_ev - exit_nd
    moic = exit_eq / sponsor
    irr = moic ** (1.0 / h) - 1.0 if moic > 0 else -1.0

    if exit_eq <= 0:
        warnings.append("Exit equity is zero or negative: the sponsor is wiped out.")

    # value creation bridge (sums exactly to exit equity - sponsor equity)
    fees = su.loc[su["Item"].isin(["Transaction fees", "Financing fees"]), "Amount"].sum()
    nd_entry = a.total_debt - a.min_cash
    ebitda_growth = (exit_ebitda - a.ebitda0) * a.entry_multiple
    multiple_exp = (a.exit_multiple - a.entry_multiple) * exit_ebitda
    deleveraging = nd_entry - exit_nd
    bridge = pd.DataFrame(
        [
            ("EBITDA growth", ebitda_growth),
            ("Multiple expansion", multiple_exp),
            ("Debt paydown / cash build", deleveraging),
            ("Fees and costs", -fees),
        ],
        columns=["Driver", "Value created"],
    )
    total = bridge["Value created"].sum()
    bridge["% of total"] = bridge["Value created"] / total if total != 0 else np.nan
    assert abs(total - (exit_eq - sponsor)) < 1e-6 * max(1.0, abs(sponsor)), "bridge does not reconcile"

    return LBOResult(
        assumptions=a, sources_uses=su, schedule=s, sponsor_equity=sponsor,
        exit_year=h, exit_ebitda=exit_ebitda, exit_ev=exit_ev,
        exit_net_debt=exit_nd, exit_equity=exit_eq, moic=moic, irr=irr,
        bridge=bridge, warnings=warnings,
    )


# ----------------------------------------------------------------------
# sensitivities
# ----------------------------------------------------------------------
def sensitivity(
    a: Assumptions,
    x_field: str, x_values: Sequence[float],
    y_field: str, y_values: Sequence[float],
    metric: str = "irr",
) -> pd.DataFrame:
    """Grid of `metric` ('irr' or 'moic') over two assumption fields.

    Rows are y_values, columns are x_values. Invalid combos give NaN.
    """
    out = pd.DataFrame(index=list(y_values), columns=list(x_values), dtype=float)
    for y in y_values:
        for x in x_values:
            try:
                res = run_lbo(replace(a, **{x_field: x, y_field: y}))
                out.loc[y, x] = getattr(res, metric)
            except ValueError:
                out.loc[y, x] = np.nan
    return out


def breakeven_exit_multiple(a: Assumptions, target_irr: float = 0.20) -> float:
    """Exit multiple needed to hit `target_irr` (closed form, since equity is linear in the multiple)."""
    res = run_lbo(a)
    h = a.hold_years
    needed_equity = res.sponsor_equity * (1 + target_irr) ** h
    return (needed_equity + res.exit_net_debt) / res.exit_ebitda


def max_entry_multiple_for_irr(a: Assumptions, target_irr: float = 0.20,
                               lo: float = 2.0, hi: float = 40.0) -> float:
    """'What can I afford to pay?' Bisection on entry multiple holding everything else fixed."""
    def irr_at(m: float) -> float:
        try:
            return run_lbo(replace(a, entry_ev=m * a.ebitda0)).irr
        except ValueError:
            return np.inf  # equity <= 0 means price is too low, treat as very high IRR
    if irr_at(lo) < target_irr:
        return float("nan")
    if irr_at(hi) > target_irr:
        return hi
    for _ in range(60):
        mid = (lo + hi) / 2
        if irr_at(mid) > target_irr:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2
