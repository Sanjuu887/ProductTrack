# ProductTrack
### SaaS Product & Growth Analytics

**Understand User Behaviour. Discover Growth Opportunities. Make Better Product Decisions.**

**Live Dashboard:** https://trackerrr.streamlit.app/

---

## About the Project

ProductTrack is an interactive B2B SaaS analytics platform built to show how a software product acquires users, guides them through onboarding, keeps them engaged, converts them into paying customers, and identifies accounts at risk of leaving.

It was built as a complete, easy-to-explore Data Analytics portfolio project combining Python, SQL, statistical testing, machine learning, and an interactive web dashboard. Whether you are a recruiter, hiring manager, student, or product stakeholder, every page explains what is being measured and what the numbers mean in plain English.

---

## Live Dashboard

Explore the live interactive application here:

**https://trackerrr.streamlit.app/**

The dashboard opens on a welcoming **Home** overview and includes **eight interactive analytical sections** covering the full SaaS customer lifecycle.

---

## Dashboard Preview

### Home Landing Page
![Home Landing Page](screenshots/00_home.png)

### Executive Overview
![Executive Overview](screenshots/01_executive_overview.png)

### Activation & Onboarding Funnel
![Activation & Onboarding Funnel](screenshots/02_activation_funnel.png)

### Engagement Analytics
![Engagement Analytics](screenshots/03_engagement_analytics.png)

### Retention Analytics
![Retention Analytics](screenshots/04_retention_heatmap.png)

### Subscription & Revenue
![Subscription & Revenue](screenshots/05_subscription_revenue.png)

### Experiment Analysis
![Experiment Analysis](screenshots/06_experiment_analysis.png)

### Churn & Customer Risk
![Churn & Customer Risk](screenshots/07_churn_analytics.png)

### Business Insights
![Business Insights](screenshots/08_business_insights.png)

---

## Business Questions We Answer

- How many users register and activate the product?
- Where in the onboarding journey do new users drop off?
- Which product features are most popular across free and paid plans?
- How many users return after 1, 7, and 30 days—and over 12 weeks?
- How many users become paying customers?
- How much Monthly Recurring Revenue (MRR) does the product generate?
- Does a redesigned onboarding experience statistically improve activation?
- Which paying customers are inactive or at risk of cancelling?

---

## Dataset

ProductTrack analyzes a **deterministic synthetic B2B SaaS dataset** (`SEED = 42`) covering **January 2024 – June 2025**:

- **100,000** simulated user accounts (`dim_users`)
- **1,459,403** tracked product events (`fact_events`)
- **799,830** grouped user sessions
- **100,000** subscription & billing records (`fact_subscriptions`)
- **23,002** randomized A/B test assignments (`fact_experiments`)

**Important Note:** All figures are generated synthetically using Python for analytics and portfolio demonstration. They do not represent real customer or company financial performance. Detailed column definitions are available in `reports/DATA_DICTIONARY.md`.

---

## Key Analytical Areas

1. **Activation & Onboarding:** Tracks the strict step-by-step journey from signup to workspace creation, team invitations, first project, core feature usage, and paid upgrade.
2. **Engagement & Feature Adoption:** Measures Daily, Weekly, and Monthly Active Users, Daily User Engagement (DAU / MAU), session depth, and feature usage by plan tier.
3. **Retention & Cohorts:** Measures 1-Day, 7-Day, and 30-Day retention alongside weekly cohort heatmaps while excluding recent cohorts that have not yet finished their observation window.
4. **Subscription & Revenue:** Tracks free-to-paid and trial-to-paid conversion, Monthly Recurring Revenue movements (new, upgrades, downgrades, cancellations), and Average Revenue Per Paying User.
5. **A/B Experimentation:** Evaluates the `onboarding_v2` product test with randomization balance checks, two-proportion hypothesis tests, 95% confidence ranges, and statistical power.
6. **Churn Prediction & Segmentation:** Separates cancelled accounts from quiet active accounts, trains time-aware machine learning models without future-data leakage, and clusters users by recency, frequency, and revenue.

---

## Technology Stack

- **Programming:** Python
- **Data Analysis:** Pandas, NumPy
- **Database:** DuckDB, SQL
- **Statistics:** Statsmodels, SciPy
- **Machine Learning:** Scikit-learn
- **Dashboard:** Streamlit, Plotly

---

## Project Workflow

```mermaid
flowchart LR
    A[Data Generation] --> B[Data Cleaning & Quality Checks]
    B --> C[SQL Analysis in DuckDB]
    C --> D[Statistical Analysis]
    D --> E[Machine Learning]
    E --> F[Interactive Dashboard]
    F --> G[Business Recommendations]
```

---

## Project Structure

```text
ProductTrack/
├── app.py                  # Main Streamlit application entry point
├── app/                    # Home landing page, 8 analytical pages, and shared UI helpers
├── src/                    # Python modules for data generation, quality, analysis, stats, and ML
├── sql/                    # DuckDB staging views, analytical marts, and business SQL queries
├── data/                   # Precomputed deployment marts, sample CSVs, and data documentation
├── notebooks/              # Five Jupyter notebooks walking through exploration to churn modeling
├── reports/                # Audit, data dictionary, data quality, methodology, and validation reports
├── scripts/                # Helper script to package lightweight marts for cloud deployment
├── screenshots/            # Rendered dashboard preview images
├── tests/                  # Automated unit, SQL, statistical, ML, and dashboard UI tests
├── requirements.txt        # Python dependencies for local setup and Streamlit Cloud
└── LICENSE                 # MIT License and original project attribution
```

---

## Key Findings (Synthetic Dataset)

- **Biggest Onboarding Drop-Off:** `61.0%` of signups (`61,029`) create a workspace, but **33.8%** (`20,621` users) drop off at the **Team Invitation** step and **30.5%** drop off at **First Project**.
- **Experiment Impact:** The `onboarding_v2` flow increased 7-day workspace activation by **+3.97 percentage points** (`60.63%` to `64.60%`, `p < 0.000001`), with a verified 50/50 split.
- **Acquisition Channel Quality:** **Customer Referral** (`12.4%` strict paid conversion) and **Partner** (`11.5%`) outperform **Paid Search** (`9.2%`).
- **Trial vs. Free Conversion:** Users starting on a **14-day trial** convert more than twice as often as free-plan users (`14.9%` vs `5.8%`).
- **Retention Curve:** User retention moves from **43.1%** (1-Day) to **25.4%** (7-Day) and **17.4%** (30-Day), stabilizing near **13.9%** at Week 12.
- **Revenue & Churn Risk:** Active Monthly Recurring Revenue reached **$826,561** across `10,359` paying accounts (`$79.79` average revenue per paying user), while `2,317` currently paying accounts have been inactive for 30+ days.

---

## Run Locally

```bash
git clone https://github.com/Sanjuu887/ProductTrack.git
cd ProductTrack

python -m venv .venv
```

On Windows:

```bash
.venv\Scripts\activate
```

On macOS / Linux:

```bash
source .venv/bin/activate
```

Install dependencies and launch the dashboard:

```bash
pip install -r requirements.txt
streamlit run app.py
```

*(Optional)* Regenerate the full 1.46M-event dataset, run all data quality checks, rebuild DuckDB SQL marts, and retrain ML models:

```bash
python -m src.run_pipeline
python -m scripts.prepare_deploy_data
```

Run automated tests:

```bash
pytest -v
```

---

## Limitations

- All data in ProductTrack is synthetically simulated (`SEED = 42`) and does not reflect real company performance.
- Predictive churn modeling restricts training features strictly to the first 30 days after paid conversion to prevent future-data leakage, yielding a realistic early-signal `0.700` ROC-AUC rather than inflated scores.

---

## License & Credits

ProductTrack includes substantial modifications and extensions to an MIT-licensed reference project (`saas-growth-analytics`, Copyright (c) 2026 Supreetha Gurrala). Original copyright and MIT license notices are preserved in the [LICENSE](LICENSE) file.
