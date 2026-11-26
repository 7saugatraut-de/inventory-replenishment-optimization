"""Independent cross-check of the headline numbers, written separately from 02_analysis.py."""
import json
import numpy as np
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
df = pd.read_parquet(ROOT / "data" / "sales_clean.parquet")
S = json.loads((OUT / "summary.json").read_text())
ok = True
def check(name, a, b, tol):
    global ok
    good = abs(a - b) <= tol
    ok &= good
    print(f"{'OK ' if good else 'BAD'} {name}: independent={a:.4f} pipeline={b:.4f}")

# 1. cleaning sanity
check("no cancelled invoices left", float(df["Invoice"].str.startswith("C").sum()), 0, 0)
check("no zero/negative qty or price", float(((df.Quantity <= 0) | (df.Price <= 0)).sum()), 0, 0)
check("revenue = qty x price", float((df.Revenue - df.Quantity * df.Price).abs().max()), 0, 1e-6)
check("no giant cancelled orders left", float((df.Quantity >= 70000).sum()), 0, 0)

# 2. ABC on training weeks (Dec 7 2009 to Jan 2 2011), recomputed with plain pandas
start, end = pd.Timestamp("2009-12-07"), pd.Timestamp("2011-01-03")
tr = df[(df.InvoiceDate >= start) & (df.InvoiceDate < end)]
r = tr.groupby("StockCode").Revenue.sum().sort_values(ascending=False)
cum = r.cumsum() / r.sum()
nA = int((cum <= 0.80).sum())
check("Class A product count", nA, S["abc"][0]["Products"], 0)
check("Class A share of products", nA / len(r), S["abc"][0]["ProductShare"], 1e-9)

# 3. one product replayed by hand: SES forecast error for the first focus SKU
z = np.load(OUT / "arrays.npz", allow_pickle=True)
A, F, n_train = z["A"], z["F"], int(z["n_train"])
a0 = A[0]; f = [a0[:4].mean()]
for t in range(1, len(a0)):
    f.append(0.1 * a0[t - 1] + 0.9 * f[-1])
check("SES forecast matches for one product", float(np.abs(np.array(f) - F[0]).max()), 0, 1e-6)

# 4. WAPE recomputed
w = np.abs(A[:, n_train:] - F[:, n_train:]).sum() / A[:, n_train:].sum()
check("test WAPE", w, S["forecast"]["test_WAPE"], 1e-9)

# 5. saving at 95% equals 1 - planned / interpolated baseline
C = pd.read_csv(OUT / "sim_compare.csv"); B = pd.read_csv(OUT / "sim_baseline.csv").sort_values("fill_rate")
row = C.iloc[3]
bi = np.interp(row.fill_rate, B.fill_rate, B.avg_inventory_value)
check("inventory saving at 95% target", 1 - row.planned_inventory / bi, row.inventory_saving, 1e-9)
print("ALL CHECKS PASSED" if ok else "SOME CHECKS FAILED")
