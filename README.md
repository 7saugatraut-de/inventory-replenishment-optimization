# Inventory Replenishment Optimization

Can a forecast-based reorder plan keep products in stock with less inventory than a simple "keep N weeks of recent sales on hand" rule? This project answers that with two years of real retail sales.

**Result:** replaying 2011 week by week, the forecast plus safety stock policy reached the same fill rate as the rule of thumb while holding **about 19% less inventory** (17% to 24% depending on the service target).

![Fill rate versus inventory for both policies](images/chart_tradeoff.png)

| Headline | Value |
|---|---|
| Inventory saved at equal fill rate (95% target) | **19%** (£315k vs £387k average inventory) |
| Fill rate at a 95% service target | **93.2%** |
| Forecast error (WAPE), 2011 test | **68%** vs 79% for "same as last week" |
| Class A products (2010 sales) | **917** products (22% of the range) = 80% of revenue |
| Products planned in detail | **517** steady Class A sellers |

## Data
[UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii): about 1 million sales lines from a UK online gift retailer, December 2009 to December 2011 (CC BY 4.0). The data is not stored in this repository; see [data/README.md](data/README.md).

## Method
1. **Clean** (`src/01_load.py`): removed duplicates, cancellation lines and the original orders they cancelled (1,410 lines, including two single orders of 80,995 and 74,215 units cancelled within minutes), zero or negative quantities and prices, and non-product lines such as postage and fees.
2. **ABC analysis** (`src/02_analysis.py`): ranked products by 2010 revenue. Class A = first 80% of revenue, B = next 15%, C = last 5%. Only 2010 data is used so the 2011 test stays unseen.
3. **Forecast**: compared six weekly methods (last week, 4 and 8 week moving averages, exponential smoothing at 0.1, 0.2 and 0.3). Exponential smoothing at 0.1 had the lowest 2010 error and was then tested on 2011.
4. **Safety stock and reorder levels**: safety stock = z × forecast error standard deviation × √(lead time + review period), with weekly ordering and a 2-week lead time.
5. **Simulation**: replayed 2011 week by week with real demand and lost sales. Each week deliveries arrive, customers buy, then an order is placed that arrives two weeks later. The first 4 weeks are a warm-up and are not scored. Both policies were run across a range of settings and compared at equal fill rate.
6. **Verification** (`src/verify.py`): recomputes the cleaning rules, ABC counts, forecast, error and savings independently.

## Results (2011, after warm-up)
| Policy | Fill rate | Average inventory |
|---|---|---|
| Rule of thumb, 6 weeks of cover | 92.8% | £368k |
| Rule of thumb, 8 weeks of cover | 96.3% | £577k |
| Forecast + safety stock, 95% target | 93.2% | £315k |
| Forecast + safety stock, 99% target | 96.0% | £419k |

## Deliverables
- [Excel workbook](reports/Inventory_Replenishment_Optimization.xlsx): summary, live reorder calculator (change service level or lead time), ABC table, forecast accuracy and simulation results
- [One-page summary (PDF)](reports/Inventory_Project_Summary.pdf)
- Charts in [images/](images) and result tables in [results/](results)

## Limits
- Inventory is valued at average selling price because cost data is not available.
- The 2-week lead time is an assumption; the data has no supplier information.
- Fill rate came in below each service target because weekly demand is lumpier than the normal-curve assumption behind the safety stock formula.
- Results come from a simulation on past data, not a live system.

## Run it
```
pip install -r requirements.txt
python src/01_load.py
python src/02_analysis.py
python src/03_charts.py
python src/04_workbook.py
python src/05_onepager.py
python src/verify.py
```

## Project structure
```
data/        download instructions (data not included)
src/         cleaning, analysis, charts, workbook, summary and verification scripts
outputs/     created when the scripts run
reports/     Excel workbook and one-page PDF
results/     result tables (CSV, JSON)
images/      charts
```

**Author:** Saugat Raut ([LinkedIn](https://www.linkedin.com/in/saugatraut/))
