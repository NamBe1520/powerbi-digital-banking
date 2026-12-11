# Digital Banking Growth, Unit Economics & Retention Analytics (Airflow + SQL + Power BI)

End-to-end digital banking data engineering and analytics platform simulating a modern Vietnamese digital bank ecosystem (**1.06M+ raw events & transactions**, **25,000 deduplicated customers**, **32,582 product holdings**, **4,348 support tickets**).

---

## 1. Architecture & Tech Stack
* **Orchestration & Ingestion (Airflow + Docker + SQL Server):**
  * Containerized **Apache Airflow 2.10.5** (`LocalExecutor` + PostgreSQL 16 + Microsoft ODBC Driver 18) via `Dockerfile` & `docker-compose.yaml`.
  * `tpbank_etl_dag.py` orchestrates idempotent ingestion of **7 raw datasets** (`customers`, `app_events`, `campaigns`, `campaign_touches`, `customer_support_tickets`, `products_holdings`, `transactions`) with row-count verification and automated data quality checks (`etl/quality/`).
* **Data Warehouse & Cleaning (SQL / Python):**
  * Star Schema transformation (`sql/01_create_star_schema.sql`) removing **38** duplicate customer profiles, **145** city formatting errors, and **250** negative-amount transaction anomalies.
* **Semantic Model & BI (`AnalystBank.pbip`):**
  * **Star Schema** (`2` Dim tables: `dim_channel`, `dim_month`; `5` Mart tables + product/CSKH/campaign tables) and **57 DAX Measures** organized across 6 display folders.
  * **4-Page Interactive Power BI Dashboard (`AnalystBank.Report`):**
    1. `1. Executive Growth` — Onboarding funnel, channel quality vs. volume, cross-sell penetration, monthly GMV.
    2. `2. Aha! & Unit Economics` — Aha! Moment lift, segment Gross Revenue vs. Promo Burn, Cohort Retention Matrix (`M0–M6`).
    3. `3. Product AUM & CSKH` — Product portfolio AUM, CASA dormancy, support ticket volume & CSAT.
    4. `4. Ops & Campaign ROI` — Monthly transaction failure monitoring and 12-campaign ROI evaluation.
* **Verified AI Analyst (`app/verified_ai_analyst.py`):** Text-to-SQL prototype with SQL guardrails blocking raw-table access and catching missing `status = 'SUCCESS'` filters.

---

## 2. Key Insights & Business Impact
* **Channel Quality over Volume:** `LiveBank 24/7` (`2,931` users) delivered **3.00M VND** Avg Net LTV (**3.8x** `Digital Ads` at **0.79M VND**), **30.3%** credit card penetration, and only **3.3%** Voucher Hunters (vs. **26.3%** in `Digital Ads`).
* **Aha! Moment Lever:** Verified users reaching **≥3 QR/Bill transactions within 14 days** (`8,572` users) achieved **4.9x** higher Net LTV (**3.44M** vs. **0.70M VND**), **74.3%** 60-day retention, and **39.8%** credit card adoption.
* **Promo Leakage:** **3,202** `Voucher Hunter (Negative ROI)` users (**12.8%**) burned **465.1M VND** in promos with negative net LTV (**-0.44 Bn VND**), while `Core High-LTV Champions` (**23.0%**) generated **72.4%** of total Net LTV (**28.48 / 39.37 Bn VND**).
* **Product & CSKH:** Total AUM reached **1,621.38 Bn VND**, but **34.8%** of CASA accounts (`7,887`) are `DORMANT`; `eKYC_Error` tickets dragged CSAT down to **2.03/5** (vs. **3.58/5** average).
* **Operational Anomaly Detection:** Caught an **11.42%** `BILL_PAYMENT` failure spike in `2026-08` (`665/5,821` failed txns, **~4.5x** the `2.3%–2.6%` baseline).

---

## 3. How to Run
### A. Power BI Dashboard
1. Open `AnalystBank.pbip` in **Power BI Desktop**.
2. *(Optional)* Export screenshots of the 4 pages into `screenshots/` for GitHub preview.

### B. Airflow + Docker Ingestion Pipeline
```bash
cd tpbank_digital_banking_project
cp .env.docker.example .env.docker   # update SQL Server credentials
docker compose up -d --build
```
Access Airflow UI at `http://localhost:8080` (`admin` / `admin`).

### C. Local Python Pipeline (No Docker)
```bash
cd tpbank_digital_banking_project
python scripts/generate_data.py
python scripts/build_warehouse.py
python scripts/export_bi_marts.py
```
