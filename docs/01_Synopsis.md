# Project No. 21: IPL / Cricket Player Performance Dashboard — Project Synopsis

## 1. Problem Statement
Cricket analysts, franchise scouts, and sports fans often evaluate IPL player performance using fragmented match spreadsheets that contain duplicate records, inconsistent franchise names, missing ball-by-ball fields, and flawed batting/bowling formulas (such as dividing runs by total innings rather than dismissals, or counting wide deliveries as balls faced). This project builds an end-to-end, verified Python, SQL (SQLite + Oracle SQL), and interactive dashboard pipeline to transform raw ball-by-ball IPL data into reliable player cards, season leaderboards, and head-to-head player comparisons.

## 2. Measurable Objectives
1. **Clean & Audit Raw Data:** Process raw match and delivery CSVs with `pandas`, resolving duplicates, legacy team names, whitespace/casing inconsistencies, invalid run/over values, and missing ball numbers while logging 100% of fixes in `reports/data_quality_log.csv`.
2. **Design a Star-Schema Warehouse:** Normalize data into 4 dimension tables (`dim_season`, `dim_team`, `dim_player`, `dim_match`) and 1 fact table (`fact_deliveries`) with SQLite and Oracle SQL DDL, views, and analytical queries.
3. **Verify Cricket Edge Cases & 5 Sample Players:** Handle not-out innings (`Runs / Dismissals`), rank ties (`DENSE_RANK` vs `RANK`), and missing balls/wides, reconciling Python and SQL totals for 5 sample players (**Virat Kohli, Rohit Sharma, MS Dhoni, Jasprit Bumrah, Rashid Khan**).
4. **Deliver Interactive Analytics & Submission Package:** Build an interactive Streamlit dashboard (with Player Cards, Season Top Performers, and a Player Comparison page), a documented Jupyter Notebook (`.ipynb`), a Power BI Desktop DAX blueprint, an SRS document, a PowerPoint presentation (`.pptx`), and an automated test suite.

## 3. Scope (In-Scope vs Out-of-Scope)
| In-Scope | Out-of-Scope |
|---|---|
| Ball-by-ball IPL batting & bowling KPIs (2020–2024) | Live real-time streaming ball ingestion |
| Star-schema SQLite DB & Oracle SQL scripts/views | Predictive ML match-outcome forecasting |
| Data-quality audit log & automated verification suite | Fielding/DRS Hawk-Eye spatial tracking |
| Interactive Streamlit app + Power BI DAX blueprint | Deploying a paid cloud Oracle DB instance |

## 4. Data Source & Tools
* **Data Source:** Kaggle-schema IPL Matches (`matches.csv`) and Ball-by-Ball Deliveries (`deliveries.csv`) dataset (reproducible deterministic generator with seeded quality defects in `src/01_generate_data.py`, supporting direct Kaggle CSV drop-in).
* **Technology Stack:** Python 3.12 (`pandas`, `numpy`, `matplotlib`, `seaborn`, `plotly`), SQLite 3, Oracle SQL (DDL, views, analytic functions), Jupyter Notebook (`.ipynb`), Streamlit, `openpyxl`, `python-pptx`, `python-docx`, Git/GitHub, VS Code.

## 5. Industry-Grade Deliverables
* Problem statement & KPI definitions + 1-page Synopsis (`docs/01_Synopsis.md`)
* Separate Software Requirements Specification (`docs/02_SRS.md` & `docs/02_SRS.docx`) with GitHub link
* ER / Star-Schema Diagram (`docs/ER_Diagram.md`) & Data Dictionary (`docs/Data_Dictionary.xlsx`)
* Python ETL, SQL & Chart Pipeline (`src/01_generate_data.py` to `04_analysis_charts.py`)
* Documented Jupyter Notebook (`notebooks/Analysis.ipynb`)
* Oracle SQL & SQLite Scripts (`sql/schema.sql`, `sql/queries.sql`, `sql/oracle_scripts.sql`)
* Interactive Streamlit Dashboard (`app/streamlit_app.py`) + Power BI DAX Blueprint
* Automated Verification Suite (`tests/test_pipeline.py` -> `reports/test_results.csv`)
* Final Report & Insights Summary (`docs/03_Report.md`), PowerPoint Deck (`docs/IPL_Performance_Deck.pptx`), and `README.md`

## 6. Six-Week Execution Plan
| Week | Phase | Key Activities | Output Artifact |
|---|---|---|---|
| Week 1 | Problem Definition & SRS | Finalize KPI formulas, edge cases, FR/NFR specifications | `01_Synopsis.md`, `02_SRS.md` |
| Week 2 | Data Ingestion & Dictionary | Generate/load Kaggle-schema raw CSVs; document schema | `data/raw/*.csv`, `Data_Dictionary.xlsx` |
| Week 3 | Cleaning & Star Schema | Build `pandas` cleaner, quality audit log, SQLite/Oracle DDL | `02_clean_data.py`, `schema.sql`, `oracle_scripts.sql` |
| Week 4 | SQL Analytics & Notebook | Write 7+ SQL queries (`RANK`, `DENSE_RANK`, `LAG`), build `.ipynb` | `queries.sql`, `Analysis.ipynb` |
| Week 5 | Dashboard & Verification | Build Streamlit app, Power BI DAX guide, run test suite | `streamlit_app.py`, `test_results.csv` |
| Week 6 | Reporting & Submission | Compile final report, PowerPoint deck, push to GitHub | `03_Report.md`, `.pptx`, GitHub Repo |

## 7. Expected Outcome
A reproducible, audit-ready analytics solution that demonstrates 100% numeric reconciliation between Python and SQL across all batting, bowling, season, and player-comparison metrics, packaged for HCL Tech Program evaluation.
