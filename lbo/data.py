"""Data layer: turns a ticker (via yfinance) or manual inputs into a `Company`.

All money values are in MILLIONS of the reporting currency.
Nothing is hardcoded about any particular company: every figure comes from the
statements or from the user.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import pandas as pd

UNIT = 1e6


class DataError(Exception):
    """Raised when financials can't be fetched or normalised."""


@dataclass
class Company:
    name: str
    ticker: str
    currency: str
    revenue: float          # last fiscal year, millions
    ebitda: float
    da_pct: float
    capex_pct: float
    nwc_pct: float          # change in NWC as % of change in revenue
    tax_rate: float
    cash: float
    debt: float
    market_cap: Optional[float] = None
    history: pd.DataFrame = field(default_factory=pd.DataFrame)
    notes: list = field(default_factory=list)

    @property
    def margin(self) -> float:
        return self.ebitda / self.revenue

    @property
    def market_ev(self) -> Optional[float]:
        if self.market_cap is None:
            return None
        return self.market_cap + self.debt - self.cash

    @property
    def revenue_cagr(self) -> float:
        h = self.history
        if h.empty or len(h) < 2 or "Revenue" not in h:
            return 0.05
        rev = h["Revenue"].dropna().sort_index()
        if len(rev) < 2 or rev.iloc[0] <= 0 or rev.iloc[-1] <= 0:
            return 0.05
        yrs = len(rev) - 1
        return float((rev.iloc[-1] / rev.iloc[0]) ** (1 / yrs) - 1)


# ----------------------------------------------------------------------
# yfinance normalisation
# ----------------------------------------------------------------------
def _row(df: Optional[pd.DataFrame], labels: list[str]) -> Optional[pd.Series]:
    """First matching row of a yfinance statement as a Series indexed by date (ascending)."""
    if df is None or df.empty:
        return None
    for lab in labels:
        if lab in df.index:
            s = pd.to_numeric(df.loc[lab], errors="coerce")
            s.index = pd.to_datetime(s.index)
            return s.sort_index()
    return None


def _clip(x: float, lo: float, hi: float) -> float:
    return float(min(max(x, lo), hi))


def from_yfinance(ticker: str, yf_ticker=None) -> Company:
    """Pull statements for `ticker`. `yf_ticker` lets tests inject a fake."""
    ticker = ticker.strip().upper()
    if not ticker:
        raise DataError("Enter a ticker.")
    try:
        if yf_ticker is None:
            import yfinance as yf
            yf_ticker = yf.Ticker(ticker)
        inc = yf_ticker.income_stmt
        bal = yf_ticker.balance_sheet
        cf = yf_ticker.cashflow
        info = yf_ticker.info or {}
    except Exception as e:  # network, rate limit, bad ticker...
        raise DataError(f"Could not reach the data source for {ticker}: {e}") from e

    rev = _row(inc, ["Total Revenue", "Operating Revenue"])
    if rev is None or rev.dropna().empty:
        raise DataError(
            f"No income statement found for {ticker}. Check the ticker "
            "(Indian stocks need .NS or .BO, e.g. RELIANCE.NS) or use manual entry."
        )
    rev = rev.dropna()
    notes: list[str] = []

    da = _row(cf, ["Depreciation And Amortization", "Depreciation Amortization Depletion",
                   "Depreciation"])
    if da is None:
        da = _row(inc, ["Reconciled Depreciation"])
    ebitda = _row(inc, ["EBITDA", "Normalized EBITDA"])
    if ebitda is None:
        ebit = _row(inc, ["Operating Income", "EBIT"])
        if ebit is not None and da is not None:
            ebitda = ebit + da.reindex(ebit.index)
            notes.append("EBITDA computed as operating income + D&A.")
    if ebitda is None or ebitda.dropna().empty:
        raise DataError(f"Could not find or derive EBITDA for {ticker}. Use manual entry.")

    capex = _row(cf, ["Capital Expenditure", "Purchase Of PPE"])
    wc = _row(cf, ["Change In Working Capital"])
    pretax = _row(inc, ["Pretax Income"])
    taxp = _row(inc, ["Tax Provision"])
    cash = _row(bal, ["Cash Cash Equivalents And Short Term Investments",
                      "Cash And Cash Equivalents"])
    debt = _row(bal, ["Total Debt"])

    last = rev.index[-1]
    revenue = float(rev.iloc[-1])
    ebitda_v = float(ebitda.dropna().iloc[-1])

    def pct_of_rev(series: Optional[pd.Series], default: float, absval=True) -> float:
        if series is None or series.dropna().empty:
            notes.append("Some ratio inputs were missing, so defaults were used. Check the sidebar.")
            return default
        v = series.dropna()
        vals, revs = [], []
        for d in v.index[-3:]:
            if d in rev.index and rev[d] > 0:
                vals.append(abs(v[d]) if absval else v[d])
                revs.append(rev[d])
        return float(np.sum(vals) / np.sum(revs)) if revs else default

    da_pct = _clip(pct_of_rev(da, 0.04), 0.0, 0.25)
    capex_pct = _clip(pct_of_rev(capex, 0.05), 0.0, 0.40)

    # NWC: average of (-change in WC) / (change in revenue) over years where revenue grew
    nwc_pct = 0.10
    if wc is not None and len(rev) >= 2:
        drev = rev.diff()
        ratios = [(-wc[d]) / drev[d] for d in wc.dropna().index
                  if d in drev.index and pd.notna(drev[d]) and drev[d] > 0]
        if ratios:
            nwc_pct = _clip(float(np.mean(ratios)), 0.0, 0.40)
        else:
            notes.append("NWC intensity could not be estimated; default 10% used.")
    else:
        notes.append("NWC intensity could not be estimated; default 10% used.")

    tax_rate = 0.25
    if pretax is not None and taxp is not None:
        p, t = pretax.dropna(), taxp.dropna()
        common = p.index.intersection(t.index)
        common = [d for d in common if p[d] > 0]
        if common:
            tax_rate = _clip(float(np.mean([t[d] / p[d] for d in common])), 0.10, 0.40)

    def latest(s: Optional[pd.Series], default=0.0) -> float:
        if s is None or s.dropna().empty:
            return default
        return float(s.dropna().iloc[-1])

    hist = pd.DataFrame({"Revenue": rev / UNIT, "EBITDA": ebitda.reindex(rev.index) / UNIT})
    hist["EBITDA margin"] = hist["EBITDA"] / hist["Revenue"]
    hist["Growth"] = hist["Revenue"].pct_change()
    if capex is not None:
        hist["Capex % rev"] = capex.abs().reindex(rev.index) / rev
    hist.index = [d.year for d in hist.index]

    mc = info.get("marketCap")
    return Company(
        name=info.get("longName") or info.get("shortName") or ticker,
        ticker=ticker,
        currency=info.get("financialCurrency") or info.get("currency") or "",
        revenue=revenue / UNIT,
        ebitda=ebitda_v / UNIT,
        da_pct=da_pct, capex_pct=capex_pct, nwc_pct=nwc_pct, tax_rate=tax_rate,
        cash=latest(cash) / UNIT, debt=latest(debt) / UNIT,
        market_cap=(mc / UNIT) if mc else None,
        history=hist, notes=notes,
    )


def from_manual(name: str, revenue: float, ebitda: float, da_pct=0.04, capex_pct=0.05,
                nwc_pct=0.10, tax_rate=0.25, cash=0.0, debt=0.0, market_cap=None,
                currency="") -> Company:
    if revenue <= 0 or ebitda <= 0:
        raise DataError("Revenue and EBITDA must be positive.")
    return Company(name=name or "Manual company", ticker="MANUAL", currency=currency,
                   revenue=revenue, ebitda=ebitda, da_pct=da_pct, capex_pct=capex_pct,
                   nwc_pct=nwc_pct, tax_rate=tax_rate, cash=cash, debt=debt,
                   market_cap=market_cap)
