"""Load UCI Online Retail II (both sheets) and save a cleaned parquet."""
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
raw = ROOT / "data" / "online_retail_II.xlsx"

sheets = pd.read_excel(raw, sheet_name=None, dtype={"StockCode": str, "Invoice": str})
df = pd.concat(sheets.values(), ignore_index=True)
print("raw rows:", len(df))

df.columns = [c.strip().replace(" ", "") for c in df.columns]
df = df.drop_duplicates()
n0 = len(df)
# orders that were later cancelled in full: same customer, product and quantity, cancelled within 1 day
is_c = df["Invoice"].str.startswith("C")
canc = df[is_c & df["CustomerID"].notna()].assign(Qty=lambda x: -x["Quantity"])
pos = df[~is_c & df["CustomerID"].notna()].reset_index()
m = canc.merge(pos, left_on=["CustomerID", "StockCode", "Qty"], right_on=["CustomerID", "StockCode", "Quantity"],
               suffixes=("_c", ""))
m = m[(m["InvoiceDate"] <= m["InvoiceDate_c"]) & (m["InvoiceDate_c"] - m["InvoiceDate"] <= pd.Timedelta(days=1))]
m = m.sort_values("InvoiceDate").drop_duplicates(["Invoice_c", "StockCode", "Qty"], keep="last")
cancelled_originals = set(m["index"])
print("cancelled original lines removed:", len(cancelled_originals))
df = df.drop(index=list(cancelled_originals))
# keep real product sales only
df = df[~df["Invoice"].str.startswith("C")]          # cancellations
df = df[(df["Quantity"] > 0) & (df["Price"] > 0)]
non_product = {"POST", "D", "M", "C2", "DOT", "BANK CHARGES", "AMAZONFEE", "S", "PADS", "B", "CRUK", "ADJUST", "ADJUST2", "TEST001", "TEST002", "SP1002"}
df = df[~df["StockCode"].str.upper().isin(non_product)]
df = df[df["StockCode"].str.match(r"^\d{5}")]       # regular product codes start with 5 digits
df["Revenue"] = df["Quantity"] * df["Price"]
df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
print("after cleaning:", len(df), "dropped:", n0 - len(df))
print("date range:", df["InvoiceDate"].min(), "to", df["InvoiceDate"].max())
print("products:", df["StockCode"].nunique(), "invoices:", df["Invoice"].nunique())

(ROOT / "data").mkdir(exist_ok=True)
df.to_parquet(ROOT / "data" / "sales_clean.parquet", index=False)
