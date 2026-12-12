"""Export the current LBO to an Excel workbook with LIVE formulas.

Change a blue input on the Inputs sheet and the whole model (debt schedule,
returns, bridge, exit-multiple x hold-period grid) recalculates in Excel.
The leverage-based sensitivity grids need a full re-run of the debt schedule,
so those are pasted as static values from the Python engine and labelled as such.
"""
from __future__ import annotations

from io import BytesIO
from typing import Optional

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter as L

from .engine import Assumptions, MAX_YEARS

BLUE = Font(color="0000FF")
BOLD = Font(bold=True)
HDR_FILL = PatternFill("solid", fgColor="1F3864")
HDR_FONT = Font(bold=True, color="FFFFFF")
SUB_FILL = PatternFill("solid", fgColor="D9E1F2")
TOP = Border(top=Side(style="thin"))

NUM = '#,##0.0;(#,##0.0);-'
PCT = '0.0%'
MULT = '0.0"x"'


def _hdr(ws, row, text, ncols=12):
    for c in range(1, ncols + 1):
        ws.cell(row, c).fill = HDR_FILL
    ws.cell(row, 1, text).font = HDR_FONT


def export_excel(a: Assumptions, company_name: str = "Company", currency: str = "",
                 static_grids: Optional[dict] = None) -> bytes:
    wb = Workbook()

    # ------------------------------------------------------------ Inputs
    ws = wb.active
    ws.title = "Inputs"
    ws["A1"] = f"LBO model - {company_name}"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = f"Figures in millions {currency}. Blue = input. Black = formula."
    inputs = [
        (4, "Revenue, year 0", a.revenue0, NUM),
        (5, "EBITDA, year 0", a.ebitda0, NUM),
        (6, "D&A % of revenue", a.da_pct, PCT),
        (7, "Capex % of revenue", a.capex_pct, PCT),
        (8, "Change in NWC % of change in revenue", a.nwc_pct, PCT),
        (9, "Tax rate", a.tax_rate, PCT),
        (10, "Entry enterprise value", a.entry_ev, NUM),
        (11, "Transaction fees % of EV", a.txn_fee_pct, PCT),
        (12, "Financing fees % of debt", a.fin_fee_pct, PCT),
        (13, "Minimum cash", a.min_cash, NUM),
        (14, "Total leverage (x entry EBITDA)", a.total_leverage, MULT),
        (15, "Senior share of total debt", a.senior_pct, PCT),
        (16, "Senior interest rate", a.senior_rate, PCT),
        (17, "Subordinated interest rate", a.sub_rate, PCT),
        (18, "Senior mandatory amortisation % of original", a.senior_amort_pct, PCT),
        (19, "Cash sweep % of excess cash", a.sweep_pct, PCT),
        (20, "Exit multiple (EV / EBITDA)", a.exit_multiple, MULT),
        (21, "Hold period (years, 1-10)", a.hold_years, "0"),
    ]
    _hdr(ws, 3, "Assumptions", 3)
    for r, label, val, fmt in inputs:
        ws.cell(r, 1, label)
        c = ws.cell(r, 2, val)
        c.font = BLUE
        c.number_format = fmt
    _hdr(ws, 22, "Derived", 3)
    derived = [
        (23, "Entry multiple (EV / EBITDA)", "=B10/B5", MULT),
        (24, "Senior debt", "=B5*B14*B15", NUM),
        (25, "Subordinated debt", "=B5*B14*(1-B15)", NUM),
        (26, "Total debt", "=B24+B25", NUM),
    ]
    for r, label, f, fmt in derived:
        ws.cell(r, 1, label)
        ws.cell(r, 2, f).number_format = fmt

    _hdr(ws, 28, "Operating path", 11)
    ws.cell(29, 1, "Year").font = BOLD
    ws.cell(30, 1, "Revenue growth")
    ws.cell(31, 1, "EBITDA margin")
    for t in range(1, MAX_YEARS + 1):
        col = 1 + t
        ws.cell(29, col, t).font = BOLD
        g = ws.cell(30, col, a.growth[t - 1]); g.font = BLUE; g.number_format = PCT
        m = ws.cell(31, col, a.margin[t - 1]); m.font = BLUE; m.number_format = PCT
    ws.column_dimensions["A"].width = 44
    for c in range(2, 12):
        ws.column_dimensions[L(c)].width = 11

    # ------------------------------------------------------------ LBO
    lb = wb.create_sheet("LBO")
    lb["A1"] = f"Operating model and debt schedule - {company_name}"
    lb["A1"].font = Font(bold=True, size=14)
    _hdr(lb, 3, "Year", MAX_YEARS + 2)
    for t in range(0, MAX_YEARS + 1):
        c = lb.cell(3, 2 + t, t); c.font = HDR_FONT; c.alignment = Alignment(horizontal="right")

    R = dict(rev=4, g=5, ebitda=6, mar=7, da=8, ebit=9, isr=10, isub=11, int=12, ebt=13,
             tax=14, ni=15, capex=16, nwc=17, fcf=18, mand=19, sweep=20, sr=21, sub=22,
             debt=23, cash=24, nd=25, nde=26, tde=27, cov=28)
    labels = {
        "rev": "Revenue", "g": "  growth %", "ebitda": "EBITDA", "mar": "  margin %",
        "da": "D&A", "ebit": "EBIT", "isr": "Interest - senior", "isub": "Interest - sub",
        "int": "Total interest", "ebt": "EBT", "tax": "Taxes", "ni": "Net income",
        "capex": "Capex", "nwc": "Change in NWC", "fcf": "Free cash flow (pre-debt repayment)",
        "mand": "Mandatory amortisation", "sweep": "Cash sweep",
        "sr": "Senior debt (end)", "sub": "Sub debt (end)", "debt": "Total debt (end)",
        "cash": "Cash (end)", "nd": "Net debt (end)", "nde": "Net debt / EBITDA",
        "tde": "Total debt / EBITDA", "cov": "EBITDA / interest",
    }
    for k, r in R.items():
        lb.cell(r, 1, labels[k])
    for k in ("ebitda", "ni", "fcf", "nd"):
        lb.cell(R[k], 1).font = BOLD

    def ref(key, col):
        return f"{L(col)}{R[key]}"

    # year 0
    lb.cell(R["rev"], 2, "=Inputs!B4")
    lb.cell(R["ebitda"], 2, "=Inputs!B5")
    lb.cell(R["mar"], 2, f"={ref('ebitda',2)}/{ref('rev',2)}")
    lb.cell(R["sr"], 2, "=Inputs!B24")
    lb.cell(R["sub"], 2, "=Inputs!B25")
    lb.cell(R["debt"], 2, f"={ref('sr',2)}+{ref('sub',2)}")
    lb.cell(R["cash"], 2, "=Inputs!B13")
    lb.cell(R["nd"], 2, f"={ref('debt',2)}-{ref('cash',2)}")
    lb.cell(R["nde"], 2, f"={ref('nd',2)}/{ref('ebitda',2)}")
    lb.cell(R["tde"], 2, f"={ref('debt',2)}/{ref('ebitda',2)}")

    for t in range(1, MAX_YEARS + 1):
        c, p = 2 + t, 1 + t          # this column, previous column
        icol = L(1 + t)              # Inputs column for year t
        f = {
            "rev": f"={ref('rev',p)}*(1+{ref('g',c)})",
            "g": f"=Inputs!{icol}30",
            "ebitda": f"={ref('rev',c)}*{ref('mar',c)}",
            "mar": f"=Inputs!{icol}31",
            "da": f"={ref('rev',c)}*Inputs!$B$6",
            "ebit": f"={ref('ebitda',c)}-{ref('da',c)}",
            "isr": f"={ref('sr',p)}*Inputs!$B$16",
            "isub": f"={ref('sub',p)}*Inputs!$B$17",
            "int": f"={ref('isr',c)}+{ref('isub',c)}",
            "ebt": f"={ref('ebit',c)}-{ref('int',c)}",
            "tax": f"=MAX({ref('ebt',c)},0)*Inputs!$B$9",
            "ni": f"={ref('ebt',c)}-{ref('tax',c)}",
            "capex": f"={ref('rev',c)}*Inputs!$B$7",
            "nwc": f"=({ref('rev',c)}-{ref('rev',p)})*Inputs!$B$8",
            "fcf": f"={ref('ni',c)}+{ref('da',c)}-{ref('capex',c)}-{ref('nwc',c)}",
            "mand": f"=MIN({ref('sr',p)},Inputs!$B$18*Inputs!$B$24)",
            "sweep": (f"=MAX(0,MIN({ref('sr',p)}-{ref('mand',c)},"
                      f"Inputs!$B$19*({ref('cash',p)}+{ref('fcf',c)}-{ref('mand',c)}-Inputs!$B$13)))"),
            "sr": f"={ref('sr',p)}-{ref('mand',c)}-{ref('sweep',c)}",
            "sub": f"={ref('sub',p)}",
            "debt": f"={ref('sr',c)}+{ref('sub',c)}",
            "cash": f"={ref('cash',p)}+{ref('fcf',c)}-{ref('mand',c)}-{ref('sweep',c)}",
            "nd": f"={ref('debt',c)}-{ref('cash',c)}",
            "nde": f"=IF({ref('ebitda',c)}>0,{ref('nd',c)}/{ref('ebitda',c)},\"\")",
            "tde": f"=IF({ref('ebitda',c)}>0,{ref('debt',c)}/{ref('ebitda',c)},\"\")",
            "cov": f"=IF({ref('int',c)}>0,{ref('ebitda',c)}/{ref('int',c)},\"\")",
        }
        for k, formula in f.items():
            lb.cell(R[k], c, formula)

    for k, r in R.items():
        fmt = PCT if k in ("g", "mar") else MULT if k in ("nde", "tde", "cov") else NUM
        for c in range(2, 3 + MAX_YEARS):
            lb.cell(r, c).number_format = fmt
    for k in ("ebitda", "fcf", "nd", "debt"):
        for c in range(1, 3 + MAX_YEARS):
            lb.cell(R[k], c).border = TOP
    lb.column_dimensions["A"].width = 38
    for c in range(2, 3 + MAX_YEARS):
        lb.column_dimensions[L(c)].width = 11
    lb.freeze_panes = "B4"

    # ------------------------------------------------------------ Returns
    rt = wb.create_sheet("Returns")
    rt["A1"] = f"Sources and uses, returns, value bridge - {company_name}"
    rt["A1"].font = Font(bold=True, size=14)
    _hdr(rt, 3, "Sources", 3)
    rt["A4"], rt["B4"] = "Senior term loan", "=Inputs!B24"
    rt["A5"], rt["B5"] = "Subordinated notes", "=Inputs!B25"
    rt["A6"], rt["B6"] = "Sponsor equity", "=B14-B4-B5"
    rt["A7"], rt["B7"] = "Total sources", "=SUM(B4:B6)"
    _hdr(rt, 9, "Uses", 3)
    rt["A10"], rt["B10"] = "Purchase enterprise value", "=Inputs!B10"
    rt["A11"], rt["B11"] = "Transaction fees", "=Inputs!B10*Inputs!B11"
    rt["A12"], rt["B12"] = "Financing fees", "=Inputs!B26*Inputs!B12"
    rt["A13"], rt["B13"] = "Minimum cash to balance sheet", "=Inputs!B13"
    rt["A14"], rt["B14"] = "Total uses", "=SUM(B10:B13)"
    for r in (4, 5, 6, 7, 10, 11, 12, 13, 14):
        rt.cell(r, 2).number_format = NUM
    for r in (4, 5, 6, 7):
        rt.cell(r, 3, f"=B{r}/$B$7").number_format = PCT
    for r in (10, 11, 12, 13, 14):
        rt.cell(r, 3, f"=B{r}/$B$14").number_format = PCT
    for r in (7, 14):
        rt.cell(r, 1).font = BOLD; rt.cell(r, 2).font = BOLD

    _hdr(rt, 16, "Returns", 3)
    ret = [
        (17, "Exit year", "=Inputs!B21", "0"),
        (18, "Exit EBITDA", "=INDEX(LBO!C6:L6,Inputs!B21)", NUM),
        (19, "Exit enterprise value", "=Inputs!B20*B18", NUM),
        (20, "Exit net debt", "=INDEX(LBO!C25:L25,Inputs!B21)", NUM),
        (21, "Exit equity value", "=B19-B20", NUM),
        (22, "Sponsor equity invested", "=B6", NUM),
        (23, "MOIC", "=B21/B22", '0.00"x"'),
        (24, "IRR", "=IF(B23>0,B23^(1/B17)-1,-1)", PCT),
    ]
    for r, label, f, fmt in ret:
        rt.cell(r, 1, label)
        rt.cell(r, 2, f).number_format = fmt
    for r in (23, 24):
        rt.cell(r, 1).font = BOLD; rt.cell(r, 2).font = BOLD

    _hdr(rt, 26, "Value creation bridge", 3)
    rt["A27"], rt["B27"] = "EBITDA growth", "=(B18-Inputs!B5)*Inputs!B23"
    rt["A28"], rt["B28"] = "Multiple expansion", "=(Inputs!B20-Inputs!B23)*B18"
    rt["A29"], rt["B29"] = "Debt paydown / cash build", "=(Inputs!B26-Inputs!B13)-B20"
    rt["A30"], rt["B30"] = "Fees and costs", "=-(B11+B12)"
    rt["A31"], rt["B31"] = "Total value created", "=SUM(B27:B30)"
    rt["A32"], rt["B32"] = "Check: exit equity - sponsor equity", "=B21-B22"
    rt["A33"], rt["B33"] = "Difference (should be 0)", "=ROUND(B31-B32,6)"
    for r in range(27, 34):
        rt.cell(r, 2).number_format = NUM
    for r in range(27, 31):
        rt.cell(r, 3, f"=IF($B$31<>0,B{r}/$B$31,\"\")").number_format = PCT
    rt["A31"].font = BOLD; rt["B31"].font = BOLD

    # live grid: IRR by exit multiple x hold period (leverage fixed, so it is exact)
    _hdr(rt, 36, "IRR: exit multiple (down) x hold period in years (across) - live formulas", 9)
    holds = [3, 4, 5, 6, 7]
    mults = [round(a.exit_multiple + d, 2) for d in (-2, -1, 0, 1, 2)]
    for j, h in enumerate(holds):
        c = rt.cell(37, 2 + j, h); c.font = BLUE; c.number_format = "0"
    for i, m in enumerate(mults):
        r = 38 + i
        c = rt.cell(r, 1, m); c.font = BLUE; c.number_format = MULT
        for j in range(len(holds)):
            col = L(2 + j)
            eq = f"($A{r}*INDEX(LBO!$C$6:$L$6,{col}$37)-INDEX(LBO!$C$25:$L$25,{col}$37))"
            rt.cell(r, 2 + j,
                    f"=IF({eq}>0,({eq}/$B$22)^(1/{col}$37)-1,-1)").number_format = PCT
    rt.column_dimensions["A"].width = 40
    for c in range(2, 8):
        rt.column_dimensions[L(c)].width = 13

    # ------------------------------------------------------------ static grids
    if static_grids:
        sg = wb.create_sheet("Sensitivity (static)")
        sg["A1"] = "Static values pasted from the Python engine at export time. They do NOT update in Excel."
        sg["A1"].font = Font(bold=True, color="C00000")
        row = 3
        for title, (grid, fmt, x_label, y_label) in static_grids.items():
            _hdr(sg, row, f"{title}   (down: {y_label}; across: {x_label})", 8)
            row += 1
            for j, x in enumerate(grid.columns):
                sg.cell(row, 2 + j, float(x)).font = BOLD
            for i, y in enumerate(grid.index):
                sg.cell(row + 1 + i, 1, float(y)).font = BOLD
                for j, x in enumerate(grid.columns):
                    v = grid.loc[y, x]
                    cell = sg.cell(row + 1 + i, 2 + j, None if pd.isna(v) else float(v))
                    cell.number_format = fmt
            row += len(grid.index) + 3
        sg.column_dimensions["A"].width = 14

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
