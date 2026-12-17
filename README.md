# ProductTrack – SaaS Product & Growth Analytics

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![DuckDB](https://img.shields.io/badge/SQL-DuckDB-FFF000?logo=duckdb&logoColor=black)](https://duckdb.org/)
[![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**ProductTrack** is an end-to-end B2B SaaS Product & Growth Analytics portfolio platform covering onboarding funnel conversion, DAU/WAU/MAU engagement, right-censored cohort retention, subscription MRR waterfalls, A/B experimentation, time-aware churn machine learning, RFM customer segmentation, and an interactive 8-page Streamlit executive dashboard.

> **Synthetic Data Disclaimer:** All datasets in ProductTrack (`100,000` user accounts and `1,459,403` events spanning January 2024 – June 2025) are deterministically generated synthetic B2B SaaS records (`SEED = 42`). No real customer or proprietary company data is used.

---

## 1. Business Problem & Objectives

A B2B SaaS project-management platform experiences healthy top-of-funnel signups across freemium and 14-day trial entry paths, yet faces onboarding drop-offs, uneven channel economics, early-week retention decay, and subscription churn. Leadership needs reliable, decision-grade answers to:

1. **Activation & Bottlenecks:** How many users register, activate (`workspace_created`), and where do onboarding drop-offs occur?
2. **Product Engagement:** What are DAU, WAU, MAU, stickiness (`DAU/MAU`), session depth, and feature adoption across tiers?
3. **Retention:** What percentage of users return on Day 1, Day 7, Day 30, and Weeks 0–12 (properly right-censored)?
4. **Monetization & Revenue:** What are free-to-paid and trial-to-paid conversion rates, Ending MRR, ARPU, and expansion/contraction?
5. **Experimentation:** Did the `onboarding_v2` flow deliver a statistically valid activation lift?
6. **Churn Risk & Segmentation:** Can early 30-day behavioral signals predict 90-day cancellation without data leakage, and how do users cluster by RFM behavior?

---

## 2. Dataset Description

| Table | Rows | Description |
|---|---:|---|
| `dim_users` | 100,000 | User firmographics (`company_size`, `industry`, `country`, `acquisition_channel`, `signup_plan`) |
| `fact_events` | 1,459,403 | Sessionized events across 7 strict onboarding stages + 7 core product features (`799,830` sessions) |
| `fact_subscriptions` | 100,000 | Trial starts, paid conversions, plan upgrades/downgrades, cancellations, `plan_mrr`, `active_mrr` |
| `fact_experiments` | 23,002 | Clean 50/50 randomized `onboarding_v2` assignments (`control=11,543`, `treatment=11,459`) |

Full schema documentation: [DATA_DICTIONARY.md](reports/DATA_DICTIONARY.md) · Automated validation: [DATA_QUALITY_REPORT.md](reports/DATA_QUALITY_REPORT.md) (`11 PASS, 0 WARN, 0 FAIL`).

---

## 3. Technology Stack

- **Data Engineering & Analysis:** Python 3.13, Pandas, NumPy
- **Analytical Database & SQL:** DuckDB (staging views, analytical marts, 11 domain business queries)
- **Statistics:** Statsmodels (`proportions_ztest`, Wilson CIs, `NormalIndPower`), SciPy (Chi-square SRM test)
- **Machine Learning:** Scikit-learn (`DummyClassifier`, `LogisticRegression`, `RandomForestClassifier`, `KMeans`, `StandardScaler`)
- **Visualization & App:** Streamlit (`st.navigation`, cached Parquet loaders), Plotly
- **Quality & Testing:** Pytest (45 unit, SQL, ML, and `AppTest` UI tests), Ruff

---

## 4. Architecture & Workflow

```mermaid
flowchart LR
    A[src/data/generator.py<br/>Vectorized 1.46M Events] --> B[data/raw/*.parquet]
    B --> C[src/data/quality.py<br/>11 Automated DQ Checks]
    C --> D[DuckDB SQL Engine<br/>sql/staging -> sql/marts]
    D --> E[data/processed/*.parquet]
    B --> F[src/machine_learning/<br/>Churn ML + RFM K-Means]
    F --> E
    E --> G[src/analysis & src/statistics<br/>Funnel, Retention, A/B, Insights]
    E --> H[scripts/prepare_deploy_data.py<br/>data/deploy/ 297.5 KB]
    H --> I[8-Page Streamlit App<br/>app.py & app/pages/]
```

---

## 5. Folder Structure

```text
ProductTrack/
├── app.py                              # Root Streamlit entry point (st.navigation)
├── app/
│   ├── Home.py                         # Landing overview & KPI summary
│   ├── pages/
│   │   ├── 01_Executive_Overview.py    # Growth pulse, MRR, alerts & highlights
│   │   ├── 02_Activation_Analysis.py   # Strict 8-step funnel, segments, TTA
│   │   ├── 03_Engagement_Analytics.py  # DAU/WAU/MAU, stickiness, feature adoption
│   │   ├── 04_Retention_Analysis.py    # Right-censored D1/D7/D30 & W0-W12 heatmap
│   │   ├── 05_Subscription_Analytics.py# MRR waterfall, ARPU, tier & channel mix
│   │   ├── 06_Experiment_Analysis.py   # SRM check, z-test, 95% CIs, power, slices
│   │   ├── 07_Churn_Analytics.py       # Out-of-time ML eval, risk tiers, K-Means RFM
│   │   └── 08_Business_Insights.py     # Findings, P1-P3 roadmap & guardrails
│   ├── components/ui.py                # Theme styling, Plotly defaults, disclaimer
│   └── utils/data_loader.py            # Cached Parquet loaders (processed -> deploy)
├── data/
│   ├── sample/                         # 200-row inspection CSVs
│   ├── deploy/                         # Precomputed marts (<300 KB) for cloud deploy
│   └── README.md
├── notebooks/                          # 5 structured exploratory/ML notebooks
├── reports/
│   ├── PROJECT_AUDIT.md                # Reference repository audit & bug findings
│   ├── DATA_DICTIONARY.md              # Raw & mart table schemas
│   ├── DATA_QUALITY_REPORT.md          # 11/11 passing DQ checks & outlier stats
│   ├── ANALYSIS_METHODOLOGY.md         # Metric, censoring, experiment & ML methods
│   ├── BUSINESS_INSIGHTS_REPORT.md     # Executive findings & action plan
│   └── PROJECT_VALIDATION_REPORT.md    # End-to-end QA & test validation
├── scripts/
│   └── prepare_deploy_data.py          # Copies processed marts to data/deploy/
├── sql/
│   ├── staging/                        # 4 cleaned DuckDB staging views
│   ├── marts/                          # 8 materialized analytical mart tables
│   └── {activation,engagement,retention,conversion,revenue,churn,experiments,customer_segmentation}/
├── src/
│   ├── data/                           # generator.py, quality.py, run_sql_models.py
│   ├── analysis/                       # funnel.py, engagement.py, retention.py, revenue.py, insights.py
│   ├── statistics/                     # experiments.py (SRM, z-test, Wilson CIs, power)
│   ├── machine_learning/               # churn.py (time-aware), segmentation.py (K-Means)
│   ├── utils/                          # config.py, formatting.py
│   └── run_pipeline.py                 # Single-command full pipeline orchestrator
├── tests/                              # 45 automated unit, SQL, ML & UI tests
├── .streamlit/config.toml              # Light SaaS theme configuration
├── requirements.txt
├── pyproject.toml
└── LICENSE
```

---

## 6. Key Business Findings & Recommendations

| Domain | Verified Metric / Finding |
|---|---|
| **Activation Funnel** | `61.0%` (`61,029`) create a workspace (median `27.8 hrs`); largest onboarding drop-off is **Invite Sent (`33.8%` step loss, `20,621` users)** followed by **First Project (`30.5%` loss)**. |
| **Channel Economics** | **Referral** (`12.4%` strict / `14.6%` total paid conversion) and **Partner** (`11.5%` / `13.1%`) outperform **Paid Search** (`9.2%` / `9.8%`). |
| **Monetization & MRR** | Trial signups convert at **>2.5x** free signups (`14.9%` vs `5.8%`). Active Paying Customers: `10,359`, Ending MRR: **\$826,561** (`$9.92M` ARR), ARPU: **\$79.79**. |
| **Retention (Right-Censored)** | **D1: `43.1%`**, **D7: `25.4%`**, **D30: `17.4%`**. Weekly retention falls to `48.6%` in W1 and stabilizes near `13.9%` by W12. |
| **Experimentation (`onboarding_v2`)** | **+3.97% absolute lift** (`+6.55%` relative; `60.63%` → `64.60%`, `p < 0.000001`, 95% CI `[+2.72%, +5.22%]`, `100%` power, SRM `p = 0.580`). |
| **Churn ML & Segmentation** | Out-of-time Random Forest achieves **0.700 ROC-AUC** (`2.0x` PR-AUC lift over `0.105` baseline) using leakage-free 30-day windows; `2,317` paying accounts are currently `>=30d` inactive. |

See [BUSINESS_INSIGHTS_REPORT.md](reports/BUSINESS_INSIGHTS_REPORT.md) for the full prioritized P1–P3 action plan.

---

## 7. Dashboard Screenshots

| Executive Overview | Activation Funnel |
|---|---|
| ![Executive Overview](screenshots/01_executive_overview.png) | ![Activation Funnel](screenshots/02_activation_funnel.png) |

| Retention Heatmap | Experiment Analysis |
|---|---|
| ![Retention Heatmap](screenshots/04_retention_heatmap.png) | ![Experiment Analysis](screenshots/06_experiment_analysis.png) |

---

## 8. Installation & How to Run

```bash
# 1. Clone and create virtual environment
git clone https://github.com/<your-username>/ProductTrack.git
cd ProductTrack
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. (Optional) Regenerate all 1.46M raw events, run DQ checks, SQL marts & ML (~45s)
python -m src.run_pipeline
python -m scripts.prepare_deploy_data

# 4. Launch the interactive 8-page dashboard
streamlit run app.py
```

The dashboard works immediately out of the box using the precomputed marts in `data/deploy/` (`297.5 KB`), or after running `python -m src.run_pipeline` to rebuild everything from scratch in `data/raw/` and `data/processed/`.

### Running Tests
```bash
pytest -v
```

---

## 9. Deployment (Streamlit Community Cloud)

ProductTrack is configured for one-click deployment on **Streamlit Community Cloud**:
1. Push this repository to GitHub (make sure `data/deploy/*.parquet` is included; `data/raw/` and `data/processed/` stay gitignored).
2. In [share.streamlit.io](https://share.streamlit.io/), select your repository, branch `main`, and set **Main file path** to `app.py`.
3. `requirements.txt` and `.streamlit/config.toml` are automatically detected. All paths are relative and cross-platform.

---

## 10. Limitations

- **Synthetic Modeling:** Behavioral correlations, channel propensity differences, and experiment lifts are generated from deterministic statistical rules (`SEED = 42`) rather than observed production logs.
- **Early-Signal Churn Horizon:** Restricting ML features strictly to the first 30 days post-paid-start eliminates future-event leakage and yields an honest `~0.700` ROC-AUC over days 31–120; mid-tenure behavioral shifts beyond day 30 are only captured during live active-account scoring.

---

## 11. License & Attribution

Released under the [MIT License](LICENSE).

- **Original Reference Project:** Adapted from [supreetha9/saas-growth-analytics](https://github.com/supreetha9/saas-growth-analytics) (`Copyright (c) 2026 Supreetha Gurrala`, MIT License).
- **Substantial ProductTrack Enhancements:** Vectorized 1.46M-event generator fixing historical MRR overwrite and experiment pre-assignment leakage; 11-check data quality framework; fixed DuckDB KPI denominators and $O(N \log N)$ MRR ledger; right-censored D1/D7/D30 and cohort retention; 11 documented domain SQL queries; SRM/power/CI statistical module; leakage-free out-of-time churn ML + K-Means segmentation; complete 8-page Streamlit dashboard; and 45 automated tests.
