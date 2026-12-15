"""
test_pipeline.py
----------------
Automated end-to-end verification suite for Project No. 21:
  - Star-schema integrity (no duplicate PKs, no nulls in required fields, FK integrity)
  - Valid cricket domain value ranges
  - Python vs SQLite reconciliation (overall totals & 5 sample players)
  - Project No. 21 Key Test Cases:
      1. Not-out innings (Batting Average = Runs / Dismissals, 0-dismissal safe)
      2. Ties in rank (DENSE_RANK vs RANK behavior)
      3. Missing balls data & wides handling (repaired ball_num, wides excluded from balls faced)
Prints PASS/FAIL per test case and writes `reports/test_results.csv`.
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

import importlib
analysis_mod = importlib.import_module("04_analysis_charts")

RAW_DIR = ROOT_DIR / "data" / "raw"
CLEAN_DIR = ROOT_DIR / "data" / "clean"
DB_PATH = ROOT_DIR / "data" / "ipl_analytics.db"
REPORTS_DIR = ROOT_DIR / "reports"
SQL_OUT_DIR = REPORTS_DIR / "sql_outputs"


def run_all_tests() -> bool:
    """Execute all validation checks and save PASS/FAIL results to CSV."""
    dim_season = pd.read_csv(CLEAN_DIR / "dim_season.csv")
    dim_team = pd.read_csv(CLEAN_DIR / "dim_team.csv")
    dim_player = pd.read_csv(CLEAN_DIR / "dim_player.csv")
    dim_match = pd.read_csv(CLEAN_DIR / "dim_match.csv")
    fact = pd.read_csv(CLEAN_DIR / "fact_deliveries.csv")
    raw_deliveries = pd.read_csv(RAW_DIR / "deliveries.csv")

    results: list[dict[str, str]] = []

    def record(test_id: str, name: str, passed: bool, details: str) -> None:
        status = "PASS" if passed else "FAIL"
        results.append({
            "test_id": test_id,
            "test_case": name,
            "status": status,
            "details": details,
        })
        print(f"[{status}] {test_id} - {name}: {details}")

    # T1: No duplicate primary keys
    dup_checks = {
        "dim_season": int(dim_season["season_id"].duplicated().sum()),
        "dim_team": int(dim_team["team_id"].duplicated().sum()),
        "dim_player": int(dim_player["player_id"].duplicated().sum()),
        "dim_match": int(dim_match["match_id"].duplicated().sum()),
        "fact_deliveries": int(fact["delivery_id"].duplicated().sum()),
    }
    record(
        "T1",
        "No duplicate primary keys",
        sum(dup_checks.values()) == 0,
        f"Duplicate counts: {dup_checks}",
    )

    # T2: No missing required fields
    req_fact = ["delivery_id", "match_id", "inning", "over_num", "ball_num", "batter_id", "bowler_id", "batsman_runs", "extra_type", "dismissal_kind"]
    req_match = ["match_id", "season_id", "match_date", "venue", "city", "team1_id", "team2_id"]
    nulls_fact = int(fact[req_fact].isna().sum().sum())
    nulls_match = int(dim_match[req_match].isna().sum().sum())
    record(
        "T2",
        "No missing required fields",
        (nulls_fact == 0) and (nulls_match == 0),
        f"Nulls in fact={nulls_fact}, match={nulls_match}",
    )

    # T3: Valid domain value ranges
    bad_runs = int(((fact["batsman_runs"] < 0) | (fact["batsman_runs"] > 6)).sum())
    bad_overs = int(((fact["over_num"] < 1) | (fact["over_num"] > 20)).sum())
    bad_balls = int(((fact["ball_num"] < 1) | (fact["ball_num"] > 12)).sum())
    bad_totals = int((fact["total_runs"] != (fact["batsman_runs"] + fact["extra_runs"])).sum())
    record(
        "T3",
        "Valid value ranges (runs, overs, balls, totals)",
        (bad_runs + bad_overs + bad_balls + bad_totals) == 0,
        f"Invalid counts -> runs={bad_runs}, overs={bad_overs}, balls={bad_balls}, totals={bad_totals}",
    )

    # T4: Foreign key / referential integrity
    orphan_matches = int((~fact["match_id"].isin(dim_match["match_id"])).sum())
    orphan_batters = int((~fact["batter_id"].isin(dim_player["player_id"])).sum())
    orphan_bowlers = int((~fact["bowler_id"].isin(dim_player["player_id"])).sum())
    orphan_teams = int((~fact["batting_team_id"].isin(dim_team["team_id"])).sum())
    record(
        "T4",
        "Referential integrity (fact -> dimension keys)",
        (orphan_matches + orphan_batters + orphan_bowlers + orphan_teams) == 0,
        f"Orphans -> match={orphan_matches}, batter={orphan_batters}, bowler={orphan_bowlers}, team={orphan_teams}",
    )

    # T5: Python total equals SQLite total
    conn = sqlite3.connect(DB_PATH)
    try:
        sql_tot = pd.read_sql_query(
            "SELECT SUM(total_runs) AS total_runs, SUM(is_wicket) AS total_wickets, COUNT(*) AS rows FROM fact_deliveries",
            conn,
        ).iloc[0]
    finally:
        conn.close()
    py_runs = int(fact["total_runs"].sum())
    py_wkts = int(fact["is_wicket"].sum())
    py_rows = int(len(fact))
    parity_ok = (py_runs == int(sql_tot["total_runs"])) and (py_wkts == int(sql_tot["total_wickets"])) and (py_rows == int(sql_tot["rows"]))
    record(
        "T5",
        "Python totals equal SQLite database totals",
        parity_ok,
        f"Python(runs={py_runs}, wkts={py_wkts}, rows={py_rows}) == SQL(runs={int(sql_tot['total_runs'])}, wkts={int(sql_tot['total_wickets'])}, rows={int(sql_tot['rows'])})",
    )

    # T6: 5 Sample Players Verification (Python vs SQL Query 3)
    bat_df = analysis_mod.compute_batting_table(fact, dim_player)
    bowl_df = analysis_mod.compute_bowling_table(fact, dim_player)
    sql_q3 = pd.read_csv(SQL_OUT_DIR / "query_3.csv")

    mismatches = []
    for _, row in sql_q3.iterrows():
        pname = row["player_name"]
        py_b_df = bat_df[bat_df["player_name"] == pname]
        py_w_df = bowl_df[bowl_df["player_name"] == pname]
        py_runs_p = int(py_b_df["runs"].iloc[0]) if not py_b_df.empty else 0
        py_sr_p = round(float(py_b_df["strike_rate"].iloc[0]), 2) if not py_b_df.empty else 0.0
        py_wkts_p = int(py_w_df["wickets"].iloc[0]) if not py_w_df.empty else 0
        if py_runs_p != int(row["total_runs"]) or py_wkts_p != int(row["wickets"]):
            mismatches.append(pname)
        if py_sr_p != round(float(row["strike_rate"]), 2):
            mismatches.append(f"{pname}(SR)")
    record(
        "T6",
        "5 sample players Python vs SQL stats reconciliation",
        (len(sql_q3) == 5) and (len(mismatches) == 0),
        f"Verified 5 players ({', '.join(sql_q3['player_name'].tolist())}); mismatches={mismatches}",
    )

    # T7: Key Test Case - Not-Out Innings Handling
    dhoni = bat_df[bat_df["player_name"] == "MS Dhoni"].iloc[0]
    expected_avg = round(dhoni["runs"] / dhoni["dismissals"], 2) if dhoni["dismissals"] > 0 else None
    not_out_ok = (dhoni["not_outs"] > 0) and (dhoni["batting_average"] == expected_avg)
    # Also test 0-dismissal synthetic edge case (no division by zero)
    mini_fact = pd.DataFrame([
        {"match_id": 9999, "inning": 1, "batter_id": 1, "batsman_runs": 45, "is_batter_ball": 30, "is_wicket": 0, "player_dismissed_id": None}
    ])
    mini_dim = dim_player[dim_player["player_id"] == 1]
    mini_res = analysis_mod.compute_batting_table(mini_fact, mini_dim).iloc[0]
    zero_out_safe = pd.isna(mini_res["batting_average"]) and (mini_res["not_outs"] == 1)
    record(
        "T7",
        "Key Test Case: Not-out innings & zero-dismissal average",
        bool(not_out_ok and zero_out_safe),
        f"MS Dhoni Innings={int(dhoni['innings'])}, Outs={int(dhoni['dismissals'])}, NotOuts={int(dhoni['not_outs'])}, Avg={dhoni['batting_average']}; 0-out edge case safe={zero_out_safe}",
    )

    # T8: Key Test Case - Ties in Rank (DENSE_RANK vs RANK)
    tied_df = pd.DataFrame({
        "player_name": ["Player A", "Player B", "Player C"],
        "runs": [500, 500, 420],
    })
    tied_df["dense_rank"] = tied_df["runs"].rank(method="dense", ascending=False).astype(int)
    tied_df["standard_rank"] = tied_df["runs"].rank(method="min", ascending=False).astype(int)
    ties_ok = (list(tied_df["dense_rank"]) == [1, 1, 2]) and (list(tied_df["standard_rank"]) == [1, 1, 3])
    record(
        "T8",
        "Key Test Case: Ties in rank (DENSE_RANK vs RANK)",
        ties_ok,
        f"Tied 500 runs -> dense_rank={list(tied_df['dense_rank'])}, standard_rank={list(tied_df['standard_rank'])}",
    )

    # T9: Key Test Case - Missing Balls Data & Wides Exclusion
    raw_missing_balls = int(raw_deliveries["ball"].isna().sum())
    clean_missing_balls = int(fact["ball_num"].isna().sum())
    wides_excluded = int(fact.loc[fact["extra_type"] == "wides", "is_batter_ball"].sum()) == 0
    record(
        "T9",
        "Key Test Case: Missing balls repaired & wides excluded from balls faced",
        (raw_missing_balls > 0) and (clean_missing_balls == 0) and wides_excluded,
        f"Raw missing balls={raw_missing_balls} -> Cleaned nulls={clean_missing_balls}; wides count as 0 batter balls={wides_excluded}",
    )

    res_df = pd.DataFrame(results)
    res_df.to_csv(REPORTS_DIR / "test_results.csv", index=False)
    all_passed = bool((res_df["status"] == "PASS").all())
    print(f"\nSummary: {(res_df['status'] == 'PASS').sum()}/{len(res_df)} tests passed -> {REPORTS_DIR / 'test_results.csv'}")
    return all_passed


if __name__ == "__main__":
    ok = run_all_tests()
    sys.exit(0 if ok else 1)
