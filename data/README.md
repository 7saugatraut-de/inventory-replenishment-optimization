# Data

This project uses the **Online Retail II** dataset from the UCI Machine Learning Repository
(Chen, D. 2012, CC BY 4.0): https://archive.ics.uci.edu/dataset/502/online+retail+ii

1. Download the zip from the page above.
2. Unzip it and place `online_retail_II.xlsx` in this `data/` folder.
3. Run `python src/01_load.py`. It writes the cleaned file `data/sales_clean.parquet`.

The raw file has two sheets (2009-2010 and 2010-2011) with about 1.07 million rows:
Invoice, StockCode, Description, Quantity, InvoiceDate, Price, Customer ID, Country.
