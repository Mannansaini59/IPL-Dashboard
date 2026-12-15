# IPL / Cricket Player Performance Dashboard (Project No. 21)

**Program:** HCL Tech Data Analytics Program  
**Domain:** Sports & Entertainment  
**GitHub Repository:** [https://github.com/Mannansaini59/ipl-player-performance-dashboard](https://github.com/Mannansaini59/ipl-player-performance-dashboard)  
**Live Deployed Dashboard (GitHub Pages):** [https://mannansaini59.github.io/ipl-player-performance-dashboard/](https://mannansaini59.github.io/ipl-player-performance-dashboard/)  
**Tech Stack:** Python 3.12 (`pandas`, `numpy`, `matplotlib`, `seaborn`, `plotly`), SQLite 3, Oracle SQL, Jupyter Notebook (`.ipynb`), Streamlit, GitHub Pages, `openpyxl`, `python-pptx`, `python-docx`

---

## 1. Problem Statement
Raw IPL ball-by-ball cricket datasets often contain duplicate records, legacy franchise aliases, player whitespace/casing inconsistencies, mixed date formats, missing ball numbers, and invalid run/over entries. In addition, standard spreadsheets frequently miscalculate **Batting Average** (ignoring not-out innings) and **Strike Rate** (counting wides as balls faced). This project implements an audited end-to-end data pipeline, a 5-table Star Schema (SQLite + Oracle SQL), a documented Jupyter Notebook, an automated verification suite, and an interactive dashboard with **Player Cards**, **Season Top Performers**, and **Head-to-Head Player Comparison**.

---

## 2. Key Verified Results
* **Dataset Scope:** `5` IPL seasons (`2020–2024`), `70` matches, `72` players, `15,956` cleaned deliveries (`23,441` total runs, `717` wickets, `1,899` fours, `1,041` sixes, `9.21` overall run rate).
* **Data Quality Fixes Logged:** `339` anomalies detected and repaired across raw inputs without silent row drops (`reports/data_quality_log.csv`).
* **Top Performers:** **Rohit Sharma** (`918` runs, Avg `65.57`, SR `168.13`) and **Sunil Narine** (`30` wickets, Econ `8.60`).
* **5 Sample Players Verification (100% Python == SQLite Parity):**

| Player | Innings (NO) | Total Runs | Batting Avg | Strike Rate | Wickets | Economy |
|---|---:|---:|---:|---:|---:|---:|
| Rohit Sharma | 17 (3) | 918 | 65.57 | 168.13 | 0 | 0.00 |
| Virat Kohli | 19 (3) | 760 | 47.50 | 155.42 | 0 | 0.00 |
| MS Dhoni | 14 (10) | 560 | 140.00 | 184.82 | 0 | 0.00 |
| Rashid Khan | 10 (4) | 71 | 11.83 | 98.61 | 27 | 8.65 |
| Jasprit Bumrah | 10 (4) | 71 | 11.83 | 87.65 | 26 | 9.18 |

* **Automated Test Suite:** `9/9 PASS` (`reports/test_results.csv`), covering PK uniqueness, zero nulls, valid ranges, FK integrity, Python-to-SQL reconciliation, not-out innings, rank ties (`DENSE_RANK` vs `RANK`), and missing ball reconstruction.

---

## 3. Folder Structure
```text
ipl-player-performance-dashboard/
├── .github/workflows/
│   └── deploy-pages.yml             # Auto-deploys ./site to GitHub Pages
├── app/
│   └── streamlit_app.py             # Interactive 4-tab Streamlit dashboard
├── site/
│   └── index.html                   # Standalone interactive web dashboard (GitHub Pages)
├── data/
│   ├── raw/                         # Raw Kaggle-schema CSVs (matches, deliveries, players_metadata)
│   ├── clean/                       # Normalized Star-Schema CSVs (dim_*, fact_deliveries)
│   └── ipl_analytics.db             # Local SQLite 3 warehouse
├── docs/
│   ├── 01_Synopsis.md               # 1-page synopsis & 6-week plan
│   ├── 02_SRS.md / 02_SRS.docx      # Software Requirements Specification (with GitHub link)
│   ├── 03_Report.md                 # Final project report & insights summary
│   ├── Data_Dictionary.xlsx         # Formatted Excel data dictionary
│   ├── Demo_Script.md               # 3-minute demo video walkthrough guide
│   ├── ER_Diagram.md                # Mermaid Star-Schema ER diagram & Power BI DAX blueprint
│   └── IPL_Performance_Deck.pptx    # 10-slide HCL submission PowerPoint presentation
├── notebooks/
│   └── Analysis.ipynb               # Documented & executed Jupyter Notebook
├── reports/
│   ├── charts/                      # 5 high-resolution PNG charts
│   ├── sql_outputs/                 # CSV outputs from sql/queries.sql
│   ├── data_quality_log.csv         # Audit log of cleaning rules & rows affected
│   ├── kpis.json                    # Exported KPI summary
│   └── test_results.csv             # PASS/FAIL results from tests/test_pipeline.py
├── sql/
│   ├── schema.sql                   # SQLite Star-Schema DDL (PK, FK, CHECK constraints)
│   ├── queries.sql                  # 7 analytical SQL queries (JOIN, GROUP BY, CASE, RANK/LAG)
│   └── oracle_scripts.sql           # Oracle 19c/21c DDL, SQL*Loader guide, Views & Queries
├── src/
│   ├── 01_generate_data.py          # Deterministic Kaggle-schema dataset generator (seed=42)
│   ├── 02_clean_data.py             # Pandas cleaning & data-quality audit logger
│   ├── 03_load_sql.py               # SQLite loader & SQL query runner
│   ├── 04_analysis_charts.py        # KPI calculator & PNG chart exporter
│   └── 05_build_artifacts.py        # Builds Data Dictionary, Notebook, SRS, Report & PPTX
├── tests/
│   └── test_pipeline.py             # 9 automated verification & edge-case tests
├── requirements.txt
└── README.md
```

---

## 4. How to Run Locally in VS Code (5 Steps)
1. **Open Workspace & Create Virtual Environment:**
   ```powershell
   cd C:\Users\Manna\.gemini\antigravity\scratch\ipl-player-performance-dashboard
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. **Install Dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```
3. **Run the End-to-End Data, SQL & Chart Pipeline:**
   ```powershell
   python src/01_generate_data.py
   python src/02_clean_data.py
   python src/03_load_sql.py
   python src/04_analysis_charts.py
   ```
4. **Verify All Tests & Generate Submission Artifacts:**
   ```powershell
   python tests/test_pipeline.py
   python src/05_build_artifacts.py
   ```
5. **Launch the Interactive Streamlit Dashboard:**
   ```powershell
   streamlit run app/streamlit_app.py
   ```

---

## 5. Assumptions, Data Source & Security Notes
* **Data Source:** Designed on Kaggle's IPL `matches.csv` and `deliveries.csv` schema (`seed=42` deterministic generator in `src/01_generate_data.py`). You can drop real Kaggle CSVs into `data/raw/` and run `02_clean_data.py` onwards without code changes.
* **Domain Assumptions:** Wides are excluded from batter `balls_faced` (`is_batter_ball = 0`), leg-byes/byes are excluded from bowler runs conceded, and `run out` dismissals are excluded from bowler wickets (`is_bowler_wicket = 0`).
* **Input Validation:** Enforced via SQL `CHECK` constraints (`over_num BETWEEN 1 AND 20`, `batsman_runs BETWEEN 0 AND 6`, valid `primary_role` and `extra_type` enums) and Pandas sanitization.
* **Power BI Note:** Binary `.pbix` files require Power BI Desktop on Windows to save; complete click-by-click setup steps, star-schema relationships, DAX measures, and a 3-page layout blueprint are provided in `docs/ER_Diagram.md`.
