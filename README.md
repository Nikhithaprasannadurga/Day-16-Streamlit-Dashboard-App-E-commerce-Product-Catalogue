# Day 16 – Streamlit Dashboard App: E-commerce Product Catalogue

## Objective
Build an interactive Streamlit dashboard for historical sales analysis using 20,000 reproducible synthetic order records.

## Dashboard features
- Sidebar filters for date range, product category and region.
- KPI cards: total sales, orders, units sold and average order value.
- Interactive Plotly charts: monthly sales trend, category sales, regional contribution and top products.
- Filtered detail table and CSV download.
- Cached data loading, input validation, friendly error handling and empty-filter handling.

## Setup and one-command run
```powershell
py -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python run.py
streamlit run app.py
```
`python run.py` creates the 20,000-row CSV and records a pipeline benchmark. `streamlit run app.py` launches the interactive dashboard.

## Tests and security
```powershell
pytest -q
python -m pip install pip-audit
pip-audit
```
GitHub Actions runs tests and pip-audit on every push and pull request.

## Outputs
- `data/historical_sales.csv`
- `outputs/benchmark.json`
- Dashboard charts and filtered CSV download.

## Design notes and trade-offs
All settings are externalised in `config/settings.json`. The dashboard caches data loading to reduce repeat work. This demo uses synthetic data, so it is not evidence of actual business performance. CSV and in-memory Pandas are appropriate for this 20,000-row example; larger datasets may need a database, query pushdown, pagination or a warehouse. Benchmark timings exclude Streamlit rendering, browser rendering and network latency, and vary by hardware.

## Resume description
Built an interactive Streamlit sales dashboard for a 20,000-record synthetic E-commerce Product Catalogue using Python, Pandas and Plotly. Implemented date, category and region filters, KPI cards, monthly sales trends, category and regional analysis, top-product charts and CSV export. Added cached data loading, input validation, automated tests, configurable settings, runtime benchmarking, GitHub Actions CI and dependency security auditing.
