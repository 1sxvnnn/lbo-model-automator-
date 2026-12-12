"""Test the yfinance normaliser against a fake that mimics yfinance's frame layout
(row labels, columns = period-end dates, newest first)."""
import pandas as pd
import pytest

from lbo.data import from_yfinance, from_manual, DataError


class FakeTicker:
    def __init__(self, drop_ebitda=False, empty=False):
        d = [pd.Timestamp("2025-03-31"), pd.Timestamp("2024-03-31"),
             pd.Timestamp("2023-03-31"), pd.Timestamp("2022-03-31")]
        inc = {"Total Revenue": [1200e6, 1100e6, 1000e6, 900e6],
               "EBITDA": [300e6, 270e6, 240e6, 210e6],
               "Operating Income": [240e6, 215e6, 190e6, 165e6],
               "Pretax Income": [200e6, 180e6, 160e6, 140e6],
               "Tax Provision": [50e6, 45e6, 40e6, 35e6]}
        if drop_ebitda:
            inc.pop("EBITDA")
        self.income_stmt = pd.DataFrame(inc, index=d).T if not empty else pd.DataFrame()
        self.balance_sheet = pd.DataFrame(
            {"Cash And Cash Equivalents": [150e6, 120e6, 100e6, 90e6],
             "Total Debt": [400e6, 420e6, 440e6, 460e6]}, index=d).T
        self.cashflow = pd.DataFrame(
            {"Depreciation And Amortization": [60e6, 55e6, 50e6, 45e6],
             "Capital Expenditure": [-70e6, -66e6, -60e6, -54e6],
             "Change In Working Capital": [-10e6, -10e6, -10e6, -5e6]}, index=d).T
        self.info = {"longName": "Test Co", "financialCurrency": "INR", "marketCap": 2500e6}


def test_normalises_units_and_order():
    c = from_yfinance("test", FakeTicker())
    assert c.revenue == pytest.approx(1200)       # millions, latest year
    assert c.ebitda == pytest.approx(300)
    assert c.cash == pytest.approx(150) and c.debt == pytest.approx(400)
    assert c.da_pct == pytest.approx((60 + 55 + 50) / (1200 + 1100 + 1000))
    assert c.capex_pct > 0
    assert c.tax_rate == pytest.approx(0.25, abs=0.01)
    assert c.market_ev == pytest.approx(2500 + 400 - 150)
    assert list(c.history.index) == [2022, 2023, 2024, 2025]
    assert c.revenue_cagr == pytest.approx((1200 / 900) ** (1 / 3) - 1)
    assert c.currency == "INR"


def test_derives_ebitda_when_missing():
    c = from_yfinance("test", FakeTicker(drop_ebitda=True))
    assert c.ebitda == pytest.approx(240 + 60)
    assert any("EBITDA computed" in n for n in c.notes)


def test_missing_statement_raises_helpful_error():
    with pytest.raises(DataError, match=r"\.NS"):
        from_yfinance("zzz", FakeTicker(empty=True))


def test_manual_validation():
    with pytest.raises(DataError):
        from_manual("x", revenue=0, ebitda=10)
    assert from_manual("x", 100, 20).margin == pytest.approx(0.2)
