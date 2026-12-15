# Project No. 21 — 3-Minute Demo Video Walkthrough Script

Use this concise script when recording your HCL Tech Program demo video:

1. **0:00–0:30 | Problem & Project Overview**
   - Show `README.md` and `docs/01_Synopsis.md`.
   - Explain the goal: analyzing IPL ball-by-ball batting & bowling performance while fixing raw data anomalies and cricket edge cases (not-out innings, rank ties, missing balls/wides).

2. **0:30–1:00 | Data Pipeline & Quality Audit**
   - Run `python src/01_generate_data.py` and `python src/02_clean_data.py` in VS Code terminal.
   - Open `reports/data_quality_log.csv` to show exact rows repaired across duplicates, team/player names, dates, missing balls, and invalid runs.

3. **1:00–1:30 | Star Schema & SQL Verification**
   - Open `sql/schema.sql`, `sql/oracle_scripts.sql`, and `sql/queries.sql`.
   - Run `python src/03_load_sql.py` and `python tests/test_pipeline.py` showing **9/9 PASS** including the 5 sample players check.

4. **1:30–2:30 | Interactive Streamlit Dashboard**
   - Run `streamlit run app/streamlit_app.py`.
   - Demonstrate Season/Team/Role slicers on **Overview & Season Leaders**.
   - Switch to **Player Cards & Leaderboards** (spotlight Virat Kohli / MS Dhoni / Jasprit Bumrah).
   - Switch to **Player Comparison** (compare Virat Kohli vs Rohit Sharma head-to-head).

5. **2:30–3:00 | HCL Submission Artifacts**
   - Show executed `notebooks/Analysis.ipynb`, `docs/02_SRS.docx` (with GitHub URL), `docs/Data_Dictionary.xlsx`, and `docs/IPL_Performance_Deck.pptx`.
