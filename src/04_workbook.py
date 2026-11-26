"""Excel workbook a hiring manager can open: summary, live reorder calculator, ABC, forecast, simulation."""
import json
import pandas as pd
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.drawing.image import Image as XLImage
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
S = json.loads((OUT / "summary.json").read_text())
B = pd.read_csv(OUT / "sim_baseline.csv"); P = pd.read_csv(OUT / "sim_planned.csv")
C = pd.read_csv(OUT / "sim_compare.csv"); fc = pd.read_csv(OUT / "forecast_accuracy.csv", index_col=0)
abc = pd.read_csv(OUT / "abc_analysis.csv"); rt = pd.read_csv(OUT / "reorder_table.csv")

HEAD = PatternFill("solid", fgColor="1C5CAB"); HFONT = Font(bold=True, color="FFFFFF")
INPUT = PatternFill("solid", fgColor="FFF4D6"); thin = Side(style="thin", color="D9D8D4")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)

def header(ws, row, cols):
    for j, c in enumerate(cols, 1):
        cell = ws.cell(row=row, column=j, value=c); cell.fill = HEAD; cell.font = HFONT
        cell.alignment = Alignment(wrap_text=True, vertical="center")

def img(path):
    im = XLImage(str(path)); im.width, im.height = im.width * 0.45, im.height * 0.45; return im

def widths(ws, w):
    for j, v in enumerate(w, 1): ws.column_dimensions[get_column_letter(j)].width = v

wb = Workbook()

# ---- Summary ----
ws = wb.active; ws.title = "Summary"
p95 = P.iloc[3]; c95 = C.iloc[3]
lines = [
    ("Inventory Replenishment Optimization", None),
    ("Data: UCI Online Retail II, a UK online gift retailer, Dec 2009 to Dec 2011 (about 1 million sales lines). ABC uses 2010 sales only.", None),
    ("", None),
    ("Key results", None),
    ("Class A products (top revenue)", f"{S['abc'][0]['Products']:,} products = {S['abc'][0]['ProductShare']:.0%} of the range, {S['abc'][0]['RevenueShare']:.0%} of revenue"),
    ("Products planned in detail", f"{S['focus_skus']} steady Class A sellers (sold in 80%+ of weeks)"),
    ("Forecast method (picked on 2010 data)", S["best_method"]),
    ("Forecast error 2011 (WAPE)", f"{S['forecast']['test_WAPE']:.0%} vs {S['naive_test_wape']:.0%} for 'same as last week'"),
    ("Policy at 95% service target", f"{p95.fill_rate:.1%} fill rate, £{p95.avg_inventory_value/1000:,.0f}k average inventory"),
    ("Rule of thumb at the same fill rate", f"£{c95.baseline_inventory_same_fill/1000:,.0f}k average inventory"),
    ("Inventory saving at equal service", f"{c95.inventory_saving:.0%} less inventory"),
    ("", None),
    ("Assumptions", None),
    ("Review and lead time", "Weekly review; an order placed at the end of a week arrives 2 weeks later"),
    ("Unmet demand", "Lost (online shoppers buy elsewhere)"),
    ("Train / test", f"{S['train_weeks']} weeks to Dec 2010 / {S['test_weeks']} weeks of 2011 (first 4 test weeks not scored)"),
    ("Inventory value", "Valued at average selling price (cost data not available)"),
]
for i, (a, b) in enumerate(lines, 1):
    ws.cell(row=i, column=1, value=a); ws.cell(row=i, column=2, value=b)
ws["A1"].font = Font(bold=True, size=14); ws["A4"].font = Font(bold=True, size=12); ws["A13"].font = Font(bold=True, size=12)
widths(ws, [38, 80])
ws.add_image(img(OUT / "chart_tradeoff.png"), "D2")

# ---- Reorder calculator (live formulas) ----
ws = wb.create_sheet("Reorder Calculator")
ws["A1"] = "Reorder calculator. Change the yellow inputs; safety stock, reorder point and order-up-to level update."; ws["A1"].font = Font(bold=True)
ws["A2"] = "Service level target"; ws["B2"] = 0.95; ws["B2"].number_format = "0%"
ws["A3"] = "Lead time (weeks)"; ws["B3"] = 2
ws["A4"] = "Review period (weeks)"; ws["B4"] = 1
ws["A5"] = "z (from service level)"; ws["B5"] = "=_xlfn.NORM.S.INV(B2)"; ws["B5"].number_format = "0.00"
for c in ("B2", "B3", "B4"): ws[c].fill = INPUT; ws[c].border = BOX
cols = ["Stock code", "Description", "Avg weekly units (2011)", "Forecast next week", "Forecast error std (units/wk)",
        "Unit price (GBP)", "Safety stock", "Reorder point", "Order-up-to level", "Safety stock value (GBP)"]
header(ws, 7, cols)
for k, r in enumerate(rt.itertuples(index=False), start=8):
    ws.cell(row=k, column=1, value=str(r[0])); ws.cell(row=k, column=2, value=r[1])
    ws.cell(row=k, column=3, value=r[3]); ws.cell(row=k, column=4, value=r[4]); ws.cell(row=k, column=5, value=r[5])
    ws.cell(row=k, column=6, value=r[10])
    ws.cell(row=k, column=7, value=f"=ROUNDUP($B$5*E{k}*SQRT($B$3+$B$4),0)")
    ws.cell(row=k, column=8, value=f"=ROUNDUP(D{k}*$B$3+$B$5*E{k}*SQRT($B$3),0)")
    ws.cell(row=k, column=9, value=f"=ROUNDUP(D{k}*($B$3+$B$4)+G{k},0)")
    ws.cell(row=k, column=10, value=f"=G{k}*F{k}"); ws.cell(row=k, column=10).number_format = "#,##0"
last = 7 + len(rt)
ws.cell(row=last + 2, column=9, value="Total safety stock value"); ws.cell(row=last + 2, column=10, value=f"=SUM(J8:J{last})")
ws.cell(row=last + 2, column=10).number_format = "£#,##0"; ws.cell(row=last + 2, column=9).font = Font(bold=True)
ws.freeze_panes = "C8"; ws.auto_filter.ref = f"A7:J{last}"
widths(ws, [11, 38, 13, 12, 14, 11, 12, 12, 13, 15]); ws.row_dimensions[7].height = 45

# ---- ABC ----
ws = wb.create_sheet("ABC Analysis")
header(ws, 1, ["Stock code", "Description", "Revenue Dec 2009 to Dec 2010 (GBP)", "Units", "Cumulative share", "Class"])
for k, r in enumerate(abc.itertuples(index=False), start=2):
    ws.append([str(r.StockCode), r.Description, round(r.Revenue, 2), int(r.Units), round(r.CumShare, 4), r.Class])
    ws.cell(row=k, column=3).number_format = "#,##0"; ws.cell(row=k, column=5).number_format = "0.0%"
ws.freeze_panes = "A2"; ws.auto_filter.ref = f"A1:F{len(abc)+1}"; widths(ws, [11, 40, 16, 10, 14, 7])
ws.add_image(img(OUT / "chart_abc.png"), "H2")

# ---- Forecast ----
ws = wb.create_sheet("Forecast Accuracy")
header(ws, 1, ["Method", "Error 2010 (train, WAPE)", "Error 2011 (test, WAPE)"])
for m, r in fc.iterrows():
    ws.append([m, r.train_WAPE, r.test_WAPE])
for row in ws.iter_rows(min_row=2, min_col=2, max_col=3):
    for c in row: c.number_format = "0.0%"
ws["A10"] = "WAPE = total absolute error / total units sold. The method was chosen on 2010 data only, then tested on 2011."
widths(ws, [28, 22, 22]); ws.add_image(img(OUT / "chart_forecast.png"), "E2")
ws.add_image(img(OUT / "chart_sku.png"), "E20")

# ---- Simulation ----
ws = wb.create_sheet("Policy Simulation")
header(ws, 1, ["Policy", "Fill rate", "Weeks with a stockout (share)", "Avg inventory (GBP)"])
for r in pd.concat([B, P]).itertuples(index=False):
    ws.append([r.setting, r.fill_rate, r.stockout_week_share, round(r.avg_inventory_value)])
for row in ws.iter_rows(min_row=2, min_col=2, max_col=3):
    for c in row: c.number_format = "0.0%"
for row in ws.iter_rows(min_row=2, min_col=4, max_col=4):
    for c in row: c.number_format = "£#,##0"
start = len(B) + len(P) + 4
ws.cell(row=start, column=1, value="Same fill rate, inventory needed").font = Font(bold=True)
header(ws, start + 1, ["Forecast policy", "Fill rate", "Rule-of-thumb inventory at that fill rate", "Forecast policy inventory", "Saving"])
for k, r in enumerate(C.itertuples(index=False), start=start + 2):
    ws.append([r.planned_setting, r.fill_rate, round(r.baseline_inventory_same_fill), round(r.planned_inventory), r.inventory_saving])
    ws.cell(row=k, column=2).number_format = "0.0%"; ws.cell(row=k, column=3).number_format = "£#,##0"
    ws.cell(row=k, column=4).number_format = "£#,##0"; ws.cell(row=k, column=5).number_format = "0%"
widths(ws, [42, 12, 22, 22, 10]); ws.add_image(img(OUT / "chart_tradeoff.png"), "G2")

wb.save(OUT / "Inventory_Replenishment_Optimization.xlsx")
print("saved workbook")
