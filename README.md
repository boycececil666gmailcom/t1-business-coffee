# cafe 砂古 本店 M&A Analysis

**1962年創業自家焙煎coffee shop | 銀座 並木通り商店街**

Specialty coffee roaster M&A due diligence pipeline — from raw data to interactive dashboard.

---

## Pipeline

```
01_raw_data/
  │
  │  step 1: external fetch
  ▼
01_raw_data/data/external/  (7 CSVs)
  │
  │  step 2: transform & build
  ▼
02_transform_and_build/
  coffee_ma.db  (SQLite DWH, 13 tables, 8 views)
  │
  │  step 3: analytics queries
  ▼
03_query_and_analyze/
  output/  (21 analytical CSVs)
  │
  │  step 4: visualization
  ▼
04_dashboard/
  app.py  →  http://127.0.0.1:8050
```

---

## Step 1 — External Data Fetch

Collects competitive intelligence from Google Maps, Tabelog, Retty, and Instagram.

```bash
cd 01_raw_data/data/external/script
python fetch_all_external.py
```

**Output:** 7 CSVs in `01_raw_data/data/external/` (reviews, ratings, followers, popular times, etc.)

---

## Step 2 — Transform & Build

Loads all raw CSVs (internal + external) into a SQLite data warehouse.

```bash
cd 02_transform_and_build
python build_db.py
```

**Input:** `01_raw_data/data/internal/` (6 CSVs) + `01_raw_data/data/external/` (7 CSVs)
**Output:** `coffee_ma.db` — 13 tables + 8 analytical views

**Internal tables:** store, financials (36 months), balance sheet (3 years), certifications, customers (1,200), employees (20)
**External tables:** Google Maps reviews (~2,767), Tabelog, Retty, Instagram, competitors, popular times, SNS monthly

---

## Step 3 — Analytics

Runs 21 pre-built SQL queries against the DWH for M&A due diligence.

```bash
cd 03_query_and_analyze
python run_queries.py
```

**Output:** 21 CSVs in `03_query_and_analyze/output/`

| Block | Queries | Content |
|---|---|---|
| Internal | Q1–Q8 | Monthly/annual P&L, cost structure, balance sheet trend, certifications, customer LTV, break-even |
| External | Q9–Q15 | Google Maps NPS, platform ratings, popular times, Instagram metrics |
| Valuation | Q16–Q18 | Multi-method EV valuation (DCF, EV/Revenue, EV/EBITDA, PBR), competitor benchmarks, SNS growth |
| Risk | Q19–Q21 | Anomaly detection, cert expiry alerts, competitor threat levels |

---

## Step 4 — Dashboard

Interactive 3-tab Dash dashboard.

```bash
cd 04_dashboard
pip install dash plotly dash-bootstrap-components kaleido
python app.py
```

**Tab 1 — Internal:** P&L trends, margins, YoY growth, cost structure, balance sheet, certifications, customer LTV, employees
**Tab 2 — External:** Google Maps NPS, cross-platform ratings, popular times heatmap, Instagram metrics, competitor threat
**Tab 3 — M&A Analysis:** Adjusted EBITDA bridge, DCF & EV sensitivity heatmaps, deal structure scenarios, LBO debt service, customer concentration & RFM, precedent transaction comps, integration risk checklist, executive summary

**Export charts:**
```bash
python app.py --save-html   # all charts as HTML
python app.py --save-png    # all charts as PNG
```

---

## Data Schema

See `02_transform_and_build/01_schema.sql` for the full DWH schema.

---

## Notes

- **API keys** for Google Places and Instagram Graph API are stored in `01_raw_data/data/external/script/api_config.env` — do not commit this file.
- **OneDrive sync:** SQLite `.db` files may occasionally be skipped by sync clients. If `coffee_ma.db` is missing, re-run `python build_db.py` in `02_transform_and_build`.
- **Run order:** Step 1 → Step 2 → (Step 3 and/or Step 4 in parallel).
