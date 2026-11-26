"""ABC analysis, weekly demand forecast, safety stock / reorder points, and a replenishment simulation.

Assumptions (stated in the write-up):
- Weekly review, supplier lead time of 2 weeks (orders placed this week arrive 2 weeks later).
- Unmet demand is lost (online shoppers buy elsewhere).
- Train = weeks before 2011-01-03, Test = 2011-01-03 to 2011-11-28 (full weeks only).
"""
import json
import numpy as np
import pandas as pd
from pathlib import Path
from math import sqrt
from statistics import NormalDist

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)
df = pd.read_parquet(ROOT / "data" / "sales_clean.parquet")

# ---------- weekly demand (Monday weeks, full weeks only) ----------
df["Week"] = df["InvoiceDate"].dt.to_period("W-SUN").dt.start_time
first_full, last_full = pd.Timestamp("2009-12-07"), pd.Timestamp("2011-11-28")
df = df[(df["Week"] >= first_full) & (df["Week"] <= last_full)]
weeks = pd.date_range(first_full, last_full, freq="W-MON")
TEST_START = pd.Timestamp("2011-01-03")

# ---------- ABC analysis on the training period only (Dec 2009 to Dec 2010), so the test year stays unseen ----------
rev = (df[df["Week"] < TEST_START]
       .groupby("StockCode").agg(Revenue=("Revenue", "sum"), Units=("Quantity", "sum"),
                                 Description=("Description", lambda s: s.mode().iat[0] if len(s.mode()) else ""))
       .sort_values("Revenue", ascending=False))
rev["CumShare"] = rev["Revenue"].cumsum() / rev["Revenue"].sum()
rev["Class"] = np.where(rev["CumShare"] <= 0.80, "A", np.where(rev["CumShare"] <= 0.95, "B", "C"))
abc = rev.groupby("Class").agg(Products=("Revenue", "size"), Revenue=("Revenue", "sum"))
abc["ProductShare"] = abc["Products"] / abc["Products"].sum()
abc["RevenueShare"] = abc["Revenue"] / abc["Revenue"].sum()
print(abc)

# ---------- weekly demand matrix ----------
dem = (df.groupby(["StockCode", "Week"])["Quantity"].sum().unstack(fill_value=0)
       .reindex(columns=weeks, fill_value=0))
price = df.groupby("StockCode").apply(lambda g: g["Revenue"].sum() / g["Quantity"].sum(), include_groups=False)

# Focus SKUs: class A items sold in at least 80% of training weeks (steady sellers a planner would manage)
train_w = [w for w in weeks if w < TEST_START]
test_w = [w for w in weeks if w >= TEST_START]
a_items = rev.index[rev["Class"] == "A"]
active = (dem.loc[dem.index.intersection(a_items), train_w] > 0).mean(axis=1)
focus = active[active >= 0.8].index.tolist()
print("A items:", len(a_items), "focus (steady A sellers):", len(focus))
D = dem.loc[focus]

# ---------- forecasting: one-step-ahead weekly forecasts ----------
def ses(series, alpha):
    f = np.empty(len(series)); f[0] = series[:4].mean()
    for t in range(1, len(series)):
        f[t] = alpha * series[t - 1] + (1 - alpha) * f[t - 1]
    return f

def ma(series, k):
    s = pd.Series(series)
    return s.shift(1).rolling(k, min_periods=1).mean().bfill().to_numpy()

def naive(series):
    return np.r_[series[0], series[:-1]]

n_train = len(train_w)
methods = {"Naive (last week)": naive, "4-week moving average": lambda s: ma(s, 4),
           "8-week moving average": lambda s: ma(s, 8)}
for a in (0.1, 0.2, 0.3):
    methods[f"Exp. smoothing a={a}"] = (lambda a: (lambda s: ses(s, a)))(a)

def wape(actual, fc):
    return np.abs(actual - fc).sum() / actual.sum()

res = {}
fc_store = {}
A = D.to_numpy(dtype=float)
for name, fn in methods.items():
    # one extra slot so F[:, t+1] (the forecast made after seeing week t) exists for every week
    F = np.vstack([fn(np.r_[A[i], 0.0]) for i in range(len(focus))])
    fc_store[name] = F
    n_all = A.shape[1]
    res[name] = {"train_WAPE": wape(A[:, 8:n_train], F[:, 8:n_train]),
                 "test_WAPE": wape(A[:, n_train:n_all], F[:, n_train:n_all])}
fc_res = pd.DataFrame(res).T.sort_values("train_WAPE")
print(fc_res)
best = fc_res.index[0]                      # chosen on TRAIN only (no peeking at test)
print("best method (chosen on train):", best)
F = fc_store[best]

# error std per SKU from the training period only (used for safety stock)
sigma = (A[:, 8:n_train] - F[:, 8:n_train]).std(axis=1, ddof=1)

# ---------- simulation ----------
# Timeline each week: (1) deliveries due this week arrive, (2) customers buy (unmet demand is lost),
# (3) at the end of the week the planner counts stock and places an order. An order placed at the end of
# week t arrives at the start of week t + L + 1, i.e. after L full weeks. It must protect weeks t+1 .. t+L+R.
L = 2          # lead time (weeks)
R = 1          # review period (weeks)
P = L + R      # protection period
WARMUP = 4     # first test weeks are not scored (the starting stock level is an assumption)

def simulate(order_up_to):
    """order_up_to: array [sku, test_week] target inventory position set at the end of each week."""
    n_sku, T = order_up_to.shape
    demand = A[:, n_train:n_train + T]
    on_hand = order_up_to[:, 0].copy()           # start at the first target, nothing on order
    pipeline = np.zeros((n_sku, L + 1))          # slot k arrives at the start of the week k+1 weeks from now
    served = total = 0.0; inv_units = np.zeros(n_sku); stockout_weeks = 0; scored = 0
    for t in range(T):
        on_hand += pipeline[:, 0]; pipeline = np.roll(pipeline, -1, axis=1); pipeline[:, -1] = 0
        d = demand[:, t]
        s = np.minimum(on_hand, d)
        if t >= WARMUP:
            served += s.sum(); total += d.sum(); stockout_weeks += (d > on_hand).sum(); scored += 1
        on_hand -= s
        if t >= WARMUP:
            inv_units += on_hand
        position = on_hand + pipeline.sum(axis=1)
        pipeline[:, -1] += np.maximum(order_up_to[:, t] - position, 0)
    pr = price.loc[focus].to_numpy()
    avg_inv_value = (inv_units / scored * pr).sum()
    weekly_sales_value = (demand[:, WARMUP:].sum(axis=1) * pr).sum() / scored
    return {"fill_rate": served / total, "stockout_week_share": stockout_weeks / (n_sku * scored),
            "avg_inventory_value": avg_inv_value, "weeks_of_cover": avg_inv_value / weekly_sales_value}

T = len(test_w)
# information available at the END of week t: actual sales through week t
trail4 = np.vstack([pd.Series(A[i]).rolling(4, min_periods=1).mean().to_numpy() for i in range(len(focus))])[:, n_train:n_train + T]
Ftest = F[:, n_train + 1:n_train + T + 1]        # forecast made after seeing week t

baseline, planned = [], []
for cover in [2, 3, 4, 5, 6, 7, 8, 10]:                       # rule of thumb: keep N weeks of recent average
    m = simulate(cover * trail4); m["setting"] = f"{cover} weeks of cover"; m["cover"] = cover; baseline.append(m)
for svc in [0.80, 0.85, 0.90, 0.95, 0.97, 0.99]:              # forecast + safety stock
    z = NormalDist().inv_cdf(svc)
    S = Ftest * P + (z * sigma * sqrt(P))[:, None]
    m = simulate(S); m["setting"] = f"forecast + safety stock ({int(svc*100)}% target)"; m["z"] = z; planned.append(m)
B = pd.DataFrame(baseline); Pn = pd.DataFrame(planned)
print(B[["setting", "fill_rate", "stockout_week_share", "avg_inventory_value", "weeks_of_cover"]])
print(Pn[["setting", "fill_rate", "stockout_week_share", "avg_inventory_value", "weeks_of_cover"]])

# compare at equal fill rate: interpolate baseline inventory needed to hit each planned fill rate
def inv_at(df_, fr):
    d = df_.sort_values("fill_rate")
    return float(np.interp(fr, d["fill_rate"], d["avg_inventory_value"]))
cmp_rows = []
for _, r in Pn.iterrows():
    if B["fill_rate"].min() <= r["fill_rate"] <= B["fill_rate"].max():
        bi = inv_at(B, r["fill_rate"])
        cmp_rows.append({"planned_setting": r["setting"], "fill_rate": r["fill_rate"],
                         "planned_inventory": r["avg_inventory_value"], "baseline_inventory_same_fill": bi,
                         "inventory_saving": 1 - r["avg_inventory_value"] / bi})
cmp = pd.DataFrame(cmp_rows)
print(cmp)

# ---------- reorder table (what a planner would hand over), using the latest data ----------
z95 = NormalDist().inv_cdf(0.95)
last_fc = F[:, -1]          # forecast for the week after the data ends
table = pd.DataFrame({
    "StockCode": focus,
    "Description": rev.loc[focus, "Description"].values,
    "Class": "A",
    "Avg weekly units (2011)": A[:, n_train:].mean(axis=1).round(0),
    "Forecast next week": last_fc.round(0),
    "Forecast error std (units/wk)": sigma.round(0),
    "Lead time (wks)": L,
    "Safety stock (95%)": np.ceil(z95 * sigma * sqrt(P)),
    "Reorder point": np.ceil(last_fc * L + z95 * sigma * sqrt(L)),
    "Order-up-to level": np.ceil(last_fc * P + z95 * sigma * sqrt(P)),
    "Unit price (GBP)": price.loc[focus].round(2).values,
}).sort_values("Avg weekly units (2011)", ascending=False)

# ---------- save ----------
rev.reset_index().to_csv(OUT / "abc_analysis.csv", index=False)
fc_res.to_csv(OUT / "forecast_accuracy.csv")
B.to_csv(OUT / "sim_baseline.csv", index=False); Pn.to_csv(OUT / "sim_planned.csv", index=False)
cmp.to_csv(OUT / "sim_compare.csv", index=False)
table.to_csv(OUT / "reorder_table.csv", index=False)
summary = {"products": int(rev.shape[0]), "abc": abc.reset_index().to_dict("records"),
           "focus_skus": len(focus), "best_method": best, "forecast": fc_res.loc[best].to_dict(),
           "naive_test_wape": fc_res.loc["Naive (last week)", "test_WAPE"],
           "lead_time_weeks": L, "train_weeks": n_train, "test_weeks": T}
(OUT / "summary.json").write_text(json.dumps(summary, indent=2, default=float))
# keep arrays for charts
np.savez(OUT / "arrays.npz", A=A, F=F[:, :A.shape[1]], weeks=np.array([str(w.date()) for w in weeks]), n_train=n_train,
         focus=np.array(focus))
