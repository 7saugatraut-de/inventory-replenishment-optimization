"""Static PNG charts for the one-page summary and README."""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
BLUE, ORANGE = "#2a78d6", "#eb6834"   # categorical slots 1 and 2 of the reference palette

plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "axes.edgecolor": GRID,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "figure.facecolor": SURF, "axes.facecolor": SURF})

def style(ax):
    ax.grid(axis="y", color=GRID, linewidth=0.8); ax.set_axisbelow(True)

# 1) Trade-off curve: fill rate vs average inventory (the headline chart)
B = pd.read_csv(OUT / "sim_baseline.csv"); P = pd.read_csv(OUT / "sim_planned.csv")
fig, ax = plt.subplots(figsize=(6.4, 3.8))
ax.plot(B["avg_inventory_value"] / 1000, B["fill_rate"] * 100, color=ORANGE, lw=2, marker="o", ms=6,
        markeredgecolor=SURF, markeredgewidth=1.5, label="Rule of thumb: N weeks of recent sales")
ax.plot(P["avg_inventory_value"] / 1000, P["fill_rate"] * 100, color=BLUE, lw=2, marker="o", ms=6,
        markeredgecolor=SURF, markeredgewidth=1.5, label="Forecast + safety stock")
r = P.iloc[3]
ax.annotate(f"95% target: {r.fill_rate*100:.1f}% fill rate\nwith £{r.avg_inventory_value/1000:.0f}k inventory",
            (r.avg_inventory_value / 1000, r.fill_rate * 100), xytext=(470, 82), color=INK, fontsize=9,
            arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
ax.set_xlabel("Average inventory held (£ thousands, at selling price)")
ax.set_ylabel("Fill rate (% of demand served)")
ax.set_title("Same fill rate with less inventory", loc="left", color=INK, fontsize=12, fontweight="bold")
ax.legend(frameon=False, loc="lower right", fontsize=9, labelcolor=INK)
ax.set_ylim(50, 100); style(ax)
fig.tight_layout(); fig.savefig(OUT / "chart_tradeoff.png", dpi=200); plt.close(fig)

# 2) ABC Pareto curve
abc = pd.read_csv(OUT / "abc_analysis.csv")
x = np.arange(1, len(abc) + 1) / len(abc) * 100
fig, ax = plt.subplots(figsize=(6.4, 3.4))
ax.plot(x, abc["CumShare"] * 100, color=BLUE, lw=2)
a_share = (abc["Class"] == "A").mean() * 100
ax.axvline(a_share, color=INK2, lw=0.8, ls="--"); ax.axhline(80, color=INK2, lw=0.8, ls="--")
ax.text(a_share + 1.5, 40, f"Class A: {a_share:.0f}% of products\nbring in 80% of revenue", color=INK, fontsize=9)
ax.set_xlabel("Share of products (ranked by revenue, %)"); ax.set_ylabel("Cumulative share of revenue (%)")
ax.set_title("ABC analysis: a few products drive most sales", loc="left", color=INK, fontsize=12, fontweight="bold")
style(ax); fig.tight_layout(); fig.savefig(OUT / "chart_abc.png", dpi=200); plt.close(fig)

# 3) Forecast accuracy by method (test period)
fc = pd.read_csv(OUT / "forecast_accuracy.csv", index_col=0).sort_values("test_WAPE")
fig, ax = plt.subplots(figsize=(6.4, 3.2))
y = np.arange(len(fc))
ax.barh(y, fc["test_WAPE"] * 100, color=BLUE, height=0.6)
for i, v in enumerate(fc["test_WAPE"] * 100):
    ax.text(v + 0.8, i, f"{v:.0f}%", va="center", color=INK, fontsize=9)
ax.set_yticks(y, fc.index); ax.invert_yaxis()
ax.set_xlabel("Forecast error, 2011 test period (WAPE, lower is better)")
ax.set_title("Smoothing beats 'same as last week'", loc="left", color=INK, fontsize=12, fontweight="bold")
ax.grid(axis="x", color=GRID, linewidth=0.8); ax.set_axisbelow(True)
fig.tight_layout(); fig.savefig(OUT / "chart_forecast.png", dpi=200); plt.close(fig)

# 4) Example SKU: demand vs forecast
z = np.load(OUT / "arrays.npz", allow_pickle=True)
A, F, weeks, n_train, focus = z["A"], z["F"], pd.to_datetime(z["weeks"]), int(z["n_train"]), list(z["focus"])
sku = "85123A" if "85123A" in focus else focus[0]
i = focus.index(sku)
fig, ax = plt.subplots(figsize=(6.4, 3.2))
ax.plot(weeks[n_train:], A[i, n_train:], color=INK2, lw=1.2, label="Actual weekly units")
ax.plot(weeks[n_train:], F[i, n_train:], color=BLUE, lw=2, label="Forecast")
ax.set_title("White Hanging Heart T-Light Holder, 2011", loc="left", color=INK, fontsize=12, fontweight="bold")
ax.set_ylabel("Units per week"); ax.legend(frameon=False, fontsize=9, labelcolor=INK); style(ax)
fig.autofmt_xdate(); fig.tight_layout(); fig.savefig(OUT / "chart_sku.png", dpi=200); plt.close(fig)
print("charts saved")
