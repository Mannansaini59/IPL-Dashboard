"""
02_clean_data.py
----------------
Reads raw CSV files from `data/raw/`, applies deterministic data-quality rules
(without silently dropping valid records), logs the exact count of rows affected
by each rule to `reports/data_quality_log.csv`, and outputs normalized star-schema
CSV tables to `data/clean/`:
  - dim_season.csv
  - dim_team.csv
  - dim_player.csv
  - dim_match.csv
  - fact_deliveries.csv
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
CLEAN_DIR = ROOT_DIR / "data" / "clean"
REPORTS_DIR = ROOT_DIR / "reports"

TEAM_ALIAS_MAP = {
    "Royal Challengers Bangalore": "Royal Challengers Bengaluru",
    "Delhi Daredevils": "Delhi Capitals",
    "Kings XI Punjab": "Punjab Kings",
    "Rising Pune Supergiants": "Rising Pune Supergiant",
}

TEAM_META = {
    "Mumbai Indians": ("MI", "Mumbai"),
    "Chennai Super Kings": ("CSK", "Chennai"),
    "Royal Challengers Bengaluru": ("RCB", "Bengaluru"),
    "Kolkata Knight Riders": ("KKR", "Kolkata"),
    "Gujarat Titans": ("GT", "Ahmedabad"),
    "Rajasthan Royals": ("RR", "Jaipur"),
    "Delhi Capitals": ("DC", "Delhi"),
    "Sunrisers Hyderabad": ("SRH", "Hyderabad"),
}

VENUE_TO_CITY = {
    "Wankhede Stadium": "Mumbai",
    "MA Chidambaram Stadium": "Chennai",
    "M Chinnaswamy Stadium": "Bengaluru",
    "Eden Gardens": "Kolkata",
    "Narendra Modi Stadium": "Ahmedabad",
    "Sawai Mansingh Stadium": "Jaipur",
    "Arun Jaitley Stadium": "Delhi",
    "Rajiv Gandhi International Stadium": "Hyderabad",
}

SEASON_CHAMPIONS = {
    2020: "Mumbai Indians",
    2021: "Chennai Super Kings",
    2022: "Gujarat Titans",
    2023: "Chennai Super Kings",
    2024: "Kolkata Knight Riders",
}


def normalize_team_series(series: pd.Series) -> tuple[pd.Series, int]:
    """Standardize whitespace and legacy IPL team names."""
    cleaned = series.astype(str).str.strip().replace(TEAM_ALIAS_MAP)
    affected = int((cleaned != series.astype(str)).sum())
    return cleaned, affected


def normalize_player_series(series: pd.Series, canonical_lookup: dict[str, str]) -> tuple[pd.Series, int]:
    """Strip whitespace and map lowercase names to canonical player spelling."""
    original = series.fillna("").astype(str)
    mapped = original.str.strip().str.lower().map(lambda x: canonical_lookup.get(x, x.title() if x else ""))
    affected = int(((original != "") & (mapped != original)).sum())
    return mapped, affected


def parse_mixed_dates(series: pd.Series) -> tuple[pd.Series, int]:
    """Parse mixed YYYY-MM-DD, DD-MM-YYYY, and YYYY/MM/DD dates into ISO YYYY-MM-DD."""
    parsed = pd.to_datetime(series, format="mixed", dayfirst=True, errors="coerce")
    iso_dates = parsed.dt.strftime("%Y-%m-%d")
    affected = int((iso_dates != series.astype(str)).sum())
    return iso_dates, affected


def clean_pipeline() -> dict[str, int]:
    """Execute end-to-end cleaning and write star-schema CSVs + quality log."""
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    matches = pd.read_csv(RAW_DIR / "matches.csv")
    deliveries = pd.read_csv(RAW_DIR / "deliveries.csv")
    players_meta = pd.read_csv(RAW_DIR / "players_metadata.csv", keep_default_na=False)

    canonical_players = {
        name.strip().lower(): name.strip()
        for name in players_meta["player_name"].dropna().unique()
    }

    quality_log: list[dict[str, object]] = []

    def log_issue(issue: str, rule: str, rows_affected: int) -> None:
        quality_log.append({
            "issue": issue,
            "rule_applied": rule,
            "rows_affected": int(rows_affected),
        })

    # 1. Deduplicate matches
    before_m = len(matches)
    matches = matches.drop_duplicates(subset=["match_id"], keep="first").reset_index(drop=True)
    log_issue("Duplicate match records", "Drop exact/key duplicates on match_id keeping first", before_m - len(matches))

    # 2. Deduplicate deliveries
    before_d = len(deliveries)
    deliveries = deliveries.drop_duplicates(subset=["delivery_id"], keep="first").reset_index(drop=True)
    log_issue("Duplicate delivery records", "Drop duplicates on delivery_id keeping first", before_d - len(deliveries))

    # 3. Standardize team names in matches & deliveries
    team_changes = 0
    for col in ["team1", "team2", "toss_winner", "winner"]:
        matches[col], cnt = normalize_team_series(matches[col])
        team_changes += cnt
    for col in ["batting_team", "bowling_team"]:
        deliveries[col], cnt = normalize_team_series(deliveries[col])
        team_changes += cnt
    log_issue("Inconsistent/legacy team names", "Strip whitespace and map legacy names (e.g., RCB/DC)", team_changes)

    # 4. Standardize mixed date formats
    matches["match_date"], date_changes = parse_mixed_dates(matches["match_date"])
    log_issue("Inconsistent date formats", "Parse mixed DD-MM-YYYY & YYYY/MM/DD into ISO YYYY-MM-DD", date_changes)

    # 5. Impute missing city from venue mapping
    missing_city_mask = matches["city"].isna() | (matches["city"].astype(str).str.strip() == "")
    missing_city_count = int(missing_city_mask.sum())
    matches.loc[missing_city_mask, "city"] = matches.loc[missing_city_mask, "venue"].map(VENUE_TO_CITY).fillna("Unknown")
    log_issue("Missing city values in matches", "Impute missing city using venue-to-city lookup dictionary", missing_city_count)

    # 6. Standardize player names (whitespace & case)
    player_changes = 0
    for col in ["batter", "bowler", "non_striker", "player_dismissed"]:
        deliveries[col], cnt = normalize_player_series(deliveries[col], canonical_players)
        player_changes += cnt
    log_issue("Inconsistent player name casing/whitespace", "Trim whitespace and map to canonical player spelling", player_changes)

    # 7. Impute missing `ball` numbers sequentially within (match_id, inning, over)
    missing_ball_mask = deliveries["ball"].isna()
    missing_ball_count = int(missing_ball_mask.sum())
    deliveries = deliveries.sort_values(["match_id", "inning", "delivery_id"]).reset_index(drop=True)
    # Repair out-of-range over numbers first using forward-fill/clamping within inning
    bad_over_mask = (deliveries["over"] < 1) | (deliveries["over"] > 20) | deliveries["over"].isna()
    bad_over_count = int(bad_over_mask.sum())
    if bad_over_count > 0:
        deliveries.loc[bad_over_mask, "over"] = np.nan
        deliveries["over"] = (
            deliveries.groupby(["match_id", "inning"])["over"]
            .ffill()
            .bfill()
            .fillna(1)
            .clip(1, 20)
            .astype(int)
        )
    log_issue("Out-of-range over numbers (<1 or >20)", "Forward-fill from prior delivery in inning and clip to [1, 20]", bad_over_count)

    if missing_ball_count > 0:
        seq_balls = deliveries.groupby(["match_id", "inning", "over"]).cumcount() + 1
        deliveries.loc[missing_ball_mask, "ball"] = seq_balls.loc[missing_ball_mask]
    deliveries["ball"] = deliveries["ball"].astype(int).clip(1, 12)
    log_issue("Missing ball numbers in deliveries", "Reconstruct missing ball index via sequential cumcount per over", missing_ball_count)

    # 8. Impute missing extra_type and dismissal_kind
    missing_extra = int(deliveries["extra_type"].isna().sum())
    deliveries["extra_type"] = deliveries["extra_type"].fillna("none").astype(str).str.strip().str.lower()
    missing_dis = int(deliveries["dismissal_kind"].isna().sum())
    deliveries["dismissal_kind"] = deliveries["dismissal_kind"].fillna("none").astype(str).str.strip().str.lower()
    log_issue("Missing extra_type / dismissal_kind flags", "Impute NaN values to 'none' for consistent aggregation", missing_extra + missing_dis)

    # 9. Repair invalid batsman_runs (<0 or >6) and recompute total_runs
    invalid_runs_mask = (deliveries["batsman_runs"] < 0) | (deliveries["batsman_runs"] > 6) | deliveries["batsman_runs"].isna()
    invalid_runs_count = int(invalid_runs_mask.sum())
    deliveries["batsman_runs"] = deliveries["batsman_runs"].fillna(0).clip(0, 6).astype(int)
    deliveries["extra_runs"] = deliveries["extra_runs"].fillna(0).clip(0, 10).astype(int)
    deliveries["total_runs"] = deliveries["batsman_runs"] + deliveries["extra_runs"]
    log_issue("Invalid batsman_runs (<0 or >6)", "Clip batsman_runs to [0, 6] and recompute total_runs = batsman + extra", invalid_runs_count)

    # 10. Compute cricket-specific analytical flags
    deliveries["is_legal_ball"] = (~deliveries["extra_type"].isin(["wides", "noballs"])).astype(int)
    deliveries["is_batter_ball"] = (deliveries["extra_type"] != "wides").astype(int)
    deliveries["is_wicket"] = deliveries["is_wicket"].fillna(0).astype(int).clip(0, 1)
    deliveries["is_bowler_wicket"] = (
        (deliveries["is_wicket"] == 1) & (deliveries["dismissal_kind"] != "run out")
    ).astype(int)

    # ------------------------------------------------------------------------
    # Build Normalized Star-Schema Tables
    # ------------------------------------------------------------------------
    seasons = sorted(matches["season"].unique())
    dim_season = pd.DataFrame([
        {
            "season_id": idx + 1,
            "season_year": int(yr),
            "champion_team": SEASON_CHAMPIONS.get(int(yr), "TBD"),
        }
        for idx, yr in enumerate(seasons)
    ])
    season_map = dict(zip(dim_season["season_year"], dim_season["season_id"]))

    all_teams = sorted(set(matches["team1"]).union(set(matches["team2"])))
    dim_team = pd.DataFrame([
        {
            "team_id": idx + 1,
            "team_name": t,
            "short_code": TEAM_META.get(t, (t[:3].upper(), "Unknown"))[0],
            "home_city": TEAM_META.get(t, (t[:3].upper(), "Unknown"))[1],
        }
        for idx, t in enumerate(all_teams)
    ])
    team_map = dict(zip(dim_team["team_name"], dim_team["team_id"]))

    # Ensure every player in deliveries exists in dim_player
    all_del_players = sorted(
        set(deliveries["batter"])
        .union(set(deliveries["bowler"]))
        .union(set(deliveries["non_striker"]))
        .union(set(deliveries.loc[deliveries["player_dismissed"] != "", "player_dismissed"]))
    )
    meta_lookup = players_meta.set_index("player_name").to_dict(orient="index")
    dim_player_rows = []
    for idx, pname in enumerate(all_del_players, start=1):
        meta = meta_lookup.get(pname, {})
        dim_player_rows.append({
            "player_id": idx,
            "player_name": pname,
            "primary_role": meta.get("primary_role", "All-Rounder"),
            "batting_style": meta.get("batting_style", "Right-hand bat"),
            "bowling_style": meta.get("bowling_style", "None"),
            "nationality": meta.get("nationality", "India"),
        })
    dim_player = pd.DataFrame(dim_player_rows)
    player_map = dict(zip(dim_player["player_name"], dim_player["player_id"]))

    dim_match = pd.DataFrame({
        "match_id": matches["match_id"].astype(int),
        "season_id": matches["season"].map(season_map).astype(int),
        "match_date": matches["match_date"],
        "venue": matches["venue"],
        "city": matches["city"],
        "team1_id": matches["team1"].map(team_map).astype(int),
        "team2_id": matches["team2"].map(team_map).astype(int),
        "toss_winner_id": matches["toss_winner"].map(team_map).astype(int),
        "toss_decision": matches["toss_decision"],
        "winner_id": matches["winner"].map(team_map),
        "result_type": matches["result_type"],
        "win_margin": matches["win_margin"].astype(int),
    })

    fact_deliveries = pd.DataFrame({
        "delivery_id": deliveries["delivery_id"].astype(int),
        "match_id": deliveries["match_id"].astype(int),
        "inning": deliveries["inning"].astype(int),
        "over_num": deliveries["over"].astype(int),
        "ball_num": deliveries["ball"].astype(int),
        "batting_team_id": deliveries["batting_team"].map(team_map).astype(int),
        "bowling_team_id": deliveries["bowling_team"].map(team_map).astype(int),
        "batter_id": deliveries["batter"].map(player_map).astype(int),
        "bowler_id": deliveries["bowler"].map(player_map).astype(int),
        "non_striker_id": deliveries["non_striker"].map(player_map).astype(int),
        "batsman_runs": deliveries["batsman_runs"].astype(int),
        "extra_runs": deliveries["extra_runs"].astype(int),
        "total_runs": deliveries["total_runs"].astype(int),
        "extra_type": deliveries["extra_type"],
        "is_legal_ball": deliveries["is_legal_ball"].astype(int),
        "is_batter_ball": deliveries["is_batter_ball"].astype(int),
        "is_wicket": deliveries["is_wicket"].astype(int),
        "is_bowler_wicket": deliveries["is_bowler_wicket"].astype(int),
        "player_dismissed_id": deliveries["player_dismissed"].map(player_map),
        "dismissal_kind": deliveries["dismissal_kind"],
    })

    # Write cleaned star-schema CSVs
    dim_season.to_csv(CLEAN_DIR / "dim_season.csv", index=False)
    dim_team.to_csv(CLEAN_DIR / "dim_team.csv", index=False)
    dim_player.to_csv(CLEAN_DIR / "dim_player.csv", index=False)
    dim_match.to_csv(CLEAN_DIR / "dim_match.csv", index=False)
    fact_deliveries.to_csv(CLEAN_DIR / "fact_deliveries.csv", index=False)

    # Also save denormalized analytical CSV for fast Streamlit / Power BI inspection
    log_df = pd.DataFrame(quality_log)
    log_df.to_csv(REPORTS_DIR / "data_quality_log.csv", index=False)

    summary = {
        "dim_season": len(dim_season),
        "dim_team": len(dim_team),
        "dim_player": len(dim_player),
        "dim_match": len(dim_match),
        "fact_deliveries": len(fact_deliveries),
        "total_issues_fixed": int(log_df["rows_affected"].sum()),
    }
    print("[OK] Data cleaning complete:", summary)
    return summary


if __name__ == "__main__":
    clean_pipeline()
