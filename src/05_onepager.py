"""One-page PDF summary for interviews."""
import json
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
S = json.loads((OUT / "summary.json").read_text())
P = pd.read_csv(OUT / "sim_planned.csv"); C = pd.read_csv(OUT / "sim_compare.csv")
p95, c95 = P.iloc[3], C.iloc[3]
INK, INK2, BLUE = "#0b0b0b", "#52514e", "#1c5cab"
plt.rcParams["font.family"] = "Segoe UI"

fig = plt.figure(figsize=(8.5, 11))
def t(x, y, s, **k): fig.text(x, y, s, color=k.pop("color", INK), va="top", **k)

t(0.07, 0.965, "Inventory Replenishment Optimization", fontsize=19, fontweight="bold")
t(0.07, 0.932, "Saugat Raut  |  github.com/7saugatraut-de/inventory-replenishment-optimization  |  Python, Excel  |  UCI Online Retail II data",
  fontsize=9.5, color=INK2)

t(0.07, 0.905, "Question", fontsize=11.5, fontweight="bold", color=BLUE)
t(0.07, 0.885, "Can a forecast-based reorder plan keep products in stock with less inventory than a simple\n"
               "\"keep N weeks of recent sales on hand\" rule?", fontsize=10)

kpis = [(f"{c95.inventory_saving:.0%}", "less inventory at the\nsame fill rate"),
        (f"{p95.fill_rate:.1%}", "fill rate at a 95%\nservice target"),
        (f"{(S['naive_test_wape']-S['forecast']['test_WAPE'])*100:.0f} pts", "lower forecast error (WAPE)\nthan \"same as last week\"")]
for i, (big, small) in enumerate(kpis):
    x = 0.07 + i * 0.30
    t(x, 0.835, big, fontsize=24, fontweight="bold", color=BLUE)
    t(x, 0.792, small, fontsize=9.5, color=INK2)

ax = fig.add_axes([0.06, 0.40, 0.88, 0.36]); ax.imshow(mpimg.imread(OUT / "chart_tradeoff.png")); ax.axis("off")

t(0.07, 0.385, "What I did", fontsize=11.5, fontweight="bold", color=BLUE)
abcA = S["abc"][0]
steps = [
    "1.  Cleaned about 1 million sales lines (removed cancelled orders, returns, fees and bad prices) and built weekly demand per product.",
    f"2.  ABC analysis on 2010 sales: {abcA['Products']:,} Class A products ({abcA['ProductShare']:.0%} of the range) made {abcA['RevenueShare']:.0%} of revenue.\n      Focused on the {S['focus_skus']} steady Class A sellers.",
    f"3.  Compared 6 weekly forecast methods. Picked exponential smoothing using 2010 data only, then tested on 2011:\n      error (WAPE) {S['forecast']['test_WAPE']:.0%} vs {S['naive_test_wape']:.0%} for \"same as last week\".",
    "4.  Set safety stock, reorder point and order-up-to level per product from forecast error, a 2-week lead time\n      and weekly ordering (Excel calculator with live formulas).",
    "5.  Replayed 2011 week by week for both policies with real demand and lost sales, and compared fill rate,\n      stockout weeks and average inventory.",
]
y = 0.36
for s in steps:
    t(0.07, y, s, fontsize=9.3); y -= 0.034 if "\n" not in s else 0.046

t(0.07, y - 0.008, "Result", fontsize=11.5, fontweight="bold", color=BLUE)
t(0.07, y - 0.030,
  f"At a 95% service target the forecast plan served {p95.fill_rate:.1%} of demand with £{p95.avg_inventory_value/1000:,.0f}k average inventory.\n"
  f"The rule of thumb needed about £{c95.baseline_inventory_same_fill/1000:,.0f}k to reach the same fill rate, so the plan held {c95.inventory_saving:.0%} less stock.",
  fontsize=9.5)
t(0.07, y - 0.085,
  "Limits: inventory valued at selling price (no cost data); lead time is assumed; fill rate came in under the 95% target because\n"
  "demand is lumpier than the normal-curve assumption behind safety stock; results are a simulation on past data.",
  fontsize=8.5, color=INK2)

fig.savefig(OUT / "Inventory_Project_Summary.pdf")
fig.savefig(OUT / "Inventory_Project_Summary.png", dpi=110)
print("saved one-pager")
