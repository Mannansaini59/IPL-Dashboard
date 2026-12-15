# Software Requirements Specification (SRS)
**Project No. 21:** IPL / Cricket Player Performance Dashboard  
**Program:** HCL Tech Data Analytics Program  
**GitHub Repository:** [https://github.com/Mannansaini59/ipl-player-performance-dashboard](https://github.com/Mannansaini59/ipl-player-performance-dashboard)  

---

## 1. Introduction
### 1.1 Purpose
This Software Requirements Specification (SRS) defines the functional, non-functional, data, and acceptance requirements for the **IPL / Cricket Player Performance Dashboard** (Project No. 21). It ensures accurate cricket KPI computation across Python (`pandas`), SQL (SQLite & Oracle SQL), Jupyter Notebook, and an interactive Streamlit dashboard.

### 1.2 Scope
The system ingests Kaggle-format IPL match and ball-by-ball delivery CSV files (`70` matches, `15,956` deliveries across `5` seasons), repairs data-quality issues (`339` logged fixes), populates a 5-table Star Schema, verifies 5 sample players across Python and SQL, and presents interactive player cards, season top performers, and a head-to-head player comparison view.

---

## 2. Overall Description
### 2.1 User Personas
| Persona | Primary Need | Dashboard / Artifact Used |
|---|---|---|
| Cricket Analyst / Scout | Compare batters & bowlers across seasons and phases | Streamlit Player Comparison & Leaderboards |
| Data Engineer / Reviewer | Audit cleaning rules, schema constraints & SQL parity | `data_quality_log.csv`, `sql/oracle_scripts.sql`, `tests/test_pipeline.py` |
| Program Evaluator (HCL) | Inspect SRS, Notebook, Power BI blueprint, and Presentation | `02_SRS.docx`, `Analysis.ipynb`, `IPL_Performance_Deck.pptx` |

### 2.2 Assumptions & Constraints
* **Assumptions:** Input files conform to Kaggle IPL `matches.csv` and `deliveries.csv` schemas; `wides` do not count toward balls faced by the batter; `run out` dismissals do not count toward bowler wickets.
* **Constraints:** Local execution runs on SQLite 3 for zero-setup portability while providing Oracle Database 19c/21c compatible DDL, views, and SQL*Loader instructions in `sql/oracle_scripts.sql`.

---

## 3. Functional Requirements
| ID | Requirement Description | Priority |
|---|---|---|
| **FR1** | The system shall ingest raw IPL match and delivery CSVs from `data/raw/` (supporting both deterministic Kaggle-schema generation and real Kaggle CSV files). | High |
| **FR2** | The cleaning pipeline (`src/02_clean_data.py`) shall deduplicate records, standardize franchise/player names, normalize mixed dates to ISO `YYYY-MM-DD`, impute missing `ball` numbers and `city` values, clamp out-of-range runs/overs, and log every fix to `reports/data_quality_log.csv`. | High |
| **FR3** | The data warehouse shall implement a Star Schema (`dim_season`, `dim_team`, `dim_player`, `dim_match`, `fact_deliveries`) with Primary Keys, Foreign Keys, and `CHECK` constraints in both SQLite and Oracle SQL. | High |
| **FR4** | Batting KPIs shall compute **Not-Out Innings** accurately (`Batting Average = Total Runs / Dismissals`, returning `NULL` safely when dismissals = 0) and exclude `wides` from `balls_faced`. | High |
| **FR5** | Bowling KPIs shall compute legal overs (`is_legal_ball / 6.0`), exclude `byes`/`legbyes`/`penalty` from runs conceded, and exclude `run out` from bowler wickets. | High |
| **FR6** | SQL analytics (`sql/queries.sql` & `sql/oracle_scripts.sql`) shall rank performers handling ties via `DENSE_RANK()` / `RANK()`, compute YoY changes via `LAG()`, and segment match phases via `CASE`. | High |
| **FR7** | The system shall verify and reconcile Runs, Batting Average, Strike Rate, and Wickets for **5 sample players** (Virat Kohli, Rohit Sharma, MS Dhoni, Jasprit Bumrah, Rashid Khan) across Python and SQL. | High |
| **FR8** | The interactive Streamlit dashboard (`app/streamlit_app.py`) shall provide Season, Team, Role, and Minimum Balls/Overs slicers that dynamically update KPI cards and charts. | High |
| **FR9** | The dashboard shall include a dedicated **Player Cards** view and a **Head-to-Head Player Comparison** page. | High |
| **FR10** | An automated test suite (`tests/test_pipeline.py`) shall execute all integrity and edge-case checks and export `reports/test_results.csv`. | Medium |

---

## 4. Non-Functional Requirements
| ID | Category | Requirement | Measurement / Verification Method |
|---|---|---|---|
| **NFR1** | Accuracy | 100% numeric reconciliation between Python `pandas` KPIs and SQLite query outputs | Verified by automated test `T5` and `T6` in `tests/test_pipeline.py` (`0` mismatches) |
| **NFR2** | Data Integrity | Zero duplicate primary keys, zero orphan foreign keys, and zero missing required fields in `data/clean/` | Verified by automated tests `T1`, `T2`, `T3`, and `T4` |
| **NFR3** | Performance | End-to-end ETL + SQL load + KPI generation executes in under 15 seconds locally; dashboard filters respond in < 1 second | Measured via script execution timing and `@st.cache_data` in Streamlit |
| **NFR4** | Reproducibility | Raw dataset generation and cleaning produce identical results across runs | Fixed PRNG seed (`seed=42`) in `src/01_generate_data.py` |
| **NFR5** | Portability | Runs on Windows/macOS/Linux with Python 3.10+ and includes Oracle 19c/21c SQL scripts | Verified locally on Python 3.12 + SQLite; Oracle DDL validated in `sql/oracle_scripts.sql` |
| **NFR6** | Usability & Security | Input bounds validation via SQL `CHECK` constraints and clean UI error states for empty filter selections | Verified in `sql/schema.sql` and `app/streamlit_app.py` |

---

## 5. Data Requirements & Acceptance Criteria
1. **Data Dictionary:** All 45 columns across 5 star-schema tables are documented in `docs/Data_Dictionary.xlsx`.
2. **Measurable Acceptance Criteria (Project No. 21):**
   * Runs, Batting Average, and Strike Rate match identically between Python and SQL for 5 sample players.
   * Top performers by season (Orange Cap & Purple Cap) are displayed accurately.
   * Interactive Player Comparison page compares any two selected players side-by-side.
   * Edge cases (**not-out innings**, **ties in rank**, **missing balls data**) pass automated test assertions.

---

## 6. Repository & Submission Links
* **GitHub Repository:** [https://github.com/Mannansaini59/ipl-player-performance-dashboard](https://github.com/Mannansaini59/ipl-player-performance-dashboard)
* **Live Deployed Dashboard (GitHub Pages):** [https://mannansaini59.github.io/ipl-player-performance-dashboard/](https://mannansaini59.github.io/ipl-player-performance-dashboard/)
* **Notebook:** `notebooks/Analysis.ipynb`
* **Interactive App:** `app/streamlit_app.py` (local) / `site/index.html` (GitHub Pages)
* **Presentation:** `docs/IPL_Performance_Deck.pptx`
