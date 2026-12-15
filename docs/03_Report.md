# Final Project Report — Project No. 21: IPL / Cricket Player Performance Dashboard

## 1. Abstract
This project delivers an end-to-end cricket analytics pipeline and interactive dashboard for IPL performance evaluation across **5 seasons** (**70 matches**, **15,956 deliveries**, **23,441 total runs**). Combining `pandas` data engineering, a 5-table Star Schema in SQLite and Oracle SQL, a documented Jupyter Notebook, an interactive Streamlit dashboard, and automated testing, the system accurately resolves cricket-specific edge cases and achieves 100% numeric reconciliation between Python and SQL.

## 2. Problem Statement
Raw ball-by-ball cricket datasets frequently contain duplicate deliveries, legacy franchise names, whitespace inconsistencies, mixed date formats, missing ball numbers, and invalid run values. Furthermore, naive aggregations miscalculate Batting Average (ignoring not-out innings) and Strike Rate (counting wides as balls faced). This project solves both data-quality hygiene and domain-accurate KPI calculation.

## 3. Data & Cleaning Summary
| Data Quality Issue | Cleaning Rule Applied | Rows / Values Affected |
|---|---|---:|
| Duplicate match records | Drop exact/key duplicates on match_id keeping first | 2 |
| Duplicate delivery records | Drop duplicates on delivery_id keeping first | 30 |
| Inconsistent/legacy team names | Strip whitespace and map legacy names (e.g., RCB/DC) | 84 |
| Inconsistent date formats | Parse mixed DD-MM-YYYY & YYYY/MM/DD into ISO YYYY-MM-DD | 41 |
| Missing city values in matches | Impute missing city using venue-to-city lookup dictionary | 5 |
| Inconsistent player name casing/whitespace | Trim whitespace and map to canonical player spelling | 28 |
| Out-of-range over numbers (<1 or >20) | Forward-fill from prior delivery in inning and clip to [1, 20] | 10 |
| Missing ball numbers in deliveries | Reconstruct missing ball index via sequential cumcount per over | 25 |
| Missing extra_type / dismissal_kind flags | Impute NaN values to 'none' for consistent aggregation | 100 |
| Invalid batsman_runs (<0 or >6) | Clip batsman_runs to [0, 6] and recompute total_runs = batsman + extra | 14 |

## 4. Architecture & Design
* **Star Schema:** `dim_season`, `dim_team`, `dim_player`, `dim_match`, and `fact_deliveries` (`sql/schema.sql` & `sql/oracle_scripts.sql`).
* **SQL Analytics:** 7 core queries (`sql/queries.sql`) using `JOIN`, `GROUP BY`, `CASE` phase segmentation, `DENSE_RANK`/`RANK` tie handling, and `LAG` season-over-season progression.
* **Interactive Dashboard:** 4-tab Streamlit application (`app/streamlit_app.py`) with sidebar slicers, Player Cards, Season Leaders, and a Head-to-Head Player Comparison page.

## 5. Implementation & Verified Results (5 Sample Players)
| Player | Innings | Not Outs | Total Runs | Batting Avg | Strike Rate | Wickets | Economy |
|---|---:|---:|---:|---:|---:|---:|---:|
| Rohit Sharma | 17 | 3 | 918 | 65.57 | 168.13 | 0 | 0.0 |
| Virat Kohli | 19 | 3 | 760 | 47.5 | 155.42 | 0 | 0.0 |
| MS Dhoni | 14 | 10 | 560 | 140.0 | 184.82 | 0 | 0.0 |
| Rashid Khan | 10 | 4 | 71 | 11.83 | 98.61 | 27 | 8.65 |
| Jasprit Bumrah | 10 | 4 | 71 | 11.83 | 87.65 | 26 | 9.18 |

### Season Orange Cap Leaders
| Season | Top Batter | Runs |
|---|---|---:|
| 2020 | David Miller | 262 |
| 2021 | Ruturaj Gaikwad | 257 |
| 2022 | Rohit Sharma | 282 |
| 2023 | Sai Sudharsan | 250 |
| 2024 | Ruturaj Gaikwad | 309 |

## 6. Insights & Recommendations
1. **Batting Consistency vs Explosiveness:** **Rohit Sharma** topped overall scoring with **918** runs (Avg **65.57**, SR **168.13**).
2. **Bowling Impact:** **Sunil Narine** led the bowling charts with **30** bowler-credited wickets at an economy rate of **8.6**.
3. **Not-Out Adjustment Matters:** Finishers like **MS Dhoni** record substantial not-out innings, making `Runs / Dismissals` essential rather than `Runs / Innings`.
4. **Recommendation:** Team selectors should evaluate middle/death-over batters jointly on strike rate and not-out-adjusted average using the Player Comparison tab.

## 7. Testing & Verification
All **9/9** automated test cases in `tests/test_pipeline.py` passed (`reports/test_results.csv`), confirming primary key uniqueness, referential integrity, domain bounds, Python-to-SQL reconciliation, not-out handling, rank tie handling, and missing ball repair.

## 8. Limitations & Future Scope
* Uses a deterministic Kaggle-schema IPL dataset (`seed=42`) so the project runs out-of-the-box; real Kaggle CSVs (`matches.csv`, `deliveries.csv`) can be dropped into `data/raw/` with zero schema changes.
* Future work includes adding ball-by-ball wagon-wheel coordinates and live API ingestion.

## 9. Conclusion
Project No. 21 meets all HCL Tech Data Analytics Program requirements, providing verified code, Oracle & SQLite scripts, interactive visuals, and complete submission documentation.

## 10. References
* Kaggle IPL Complete Dataset Schema (`matches.csv`, `deliveries.csv`)
* GitHub Repository: [https://github.com/Mannansaini59/ipl-player-performance-dashboard](https://github.com/Mannansaini59/ipl-player-performance-dashboard)
