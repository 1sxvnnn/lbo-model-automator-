# LBO Model Automator

Pull a company's financials, run an LBO, and flex leverage, exit multiple and hold period live.

## Run it
```
pip install -r requirements.txt
streamlit run app.py
```
Run from this folder. Enter a Yahoo Finance ticker (Indian stocks: `RELIANCE.NS`, `TCS.NS`) and press
**Load financials**, or switch to **Manual entry** for private companies or when Yahoo has gaps.

## What it does
- Pulls revenue, EBITDA, D&A, capex, NWC intensity, tax rate, cash, debt and market cap, and uses them as defaults.
- Entry price by takeover premium or EV/EBITDA; sources and uses; senior + sub debt; cash sweep.
- IRR, MOIC, value-creation bridge, break-even exit multiple, and the maximum entry multiple for your target IRR.
- Sensitivity heatmaps, Base/Upside/Downside scenarios, a "Learn" tab.
- Excel export with live formulas (change a blue input in Excel and everything recalculates).

## Layout
- `lbo/engine.py`: the model (no UI). `lbo/data.py`: data pull. `lbo/excel_export.py`: workbook. `app.py`: UI.
- `pytest` runs the tests. The Excel tests recalculate the workbook in LibreOffice and reconcile it to the engine.

## Modelling choices
Interest on opening balances (no circularity), one senior tranche with mandatory amortisation + sweep, one bullet
sub tranche, fees paid at close, no revolver/dividends/management rollover. Extend `run_lbo` to add those.
