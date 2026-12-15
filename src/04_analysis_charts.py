"""
04_analysis_charts.py
---------------------
Computes batting, bowling, season, and phase-wise KPIs from the cleaned star
schema in `data/clean/`, writes `reports/kpis.json`, and generates 5 high-res
PNG charts in `reports/charts/` for the report, notebook, and presentation:
  1. top_10_run_scorers.png
  2. top_10_wicket_takers.png
  3. season_run_trends_5_players.png
  4. match_phase_scoring_profile.png
  5. team_win_percentage.png
"""

from __future__ import annotations

import json
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


ROOT_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = ROOT_DIR / "data" / "clean"
REPORTS_DIR = ROOT_DIR / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"

SAMPLE_5_PLAYERS = [
    "Virat Kohli",
    "Rohit Sharma",
    "MS Dhoni",
    "Jasprit Bumrah",
    "Rashid Khan",
]


def load_star_schema() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load cleaned star-schema tables."""
    dim_season = pd.read_csv(CLEAN_DIR / "dim_season.csv")
    dim_team = pd.read_csv(CLEAN_DIR / "dim_team.csv")
    dim_player = pd.read_csv(CLEAN_DIR / "dim_player.csv")
    dim_match = pd.read_csv(CLEAN_DIR / "dim_match.csv")
    fact_deliveries = pd.read_csv(CLEAN_DIR / "fact_deliveries.csv")
    return dim_season, dim_team, dim_player, dim_match, fact_deliveries


def compute_batting_table(fact: pd.DataFrame, dim_player: pd.DataFrame) -> pd.DataFrame:
    """Compute batting KPIs handling not-out innings and wides accurately."""
    fact = fact.copy()
    fact["inning_key"] = fact["match_id"].astype(str) + "-" + fact["inning"].astype(str)

    bat = (
        fact.groupby("batter_id", as_index=False)
        .agg(
            innings=("inning_key", "nunique"),
            runs=("batsman_runs", "sum"),
            balls_faced=("is_batter_ball", "sum"),
            fours=("batsman_runs", lambda s: int((s == 4).sum())),
            sixes=("batsman_runs", lambda s: int((s == 6).sum())),
            dot_balls=("batsman_runs", lambda s: int((s == 0).sum())),
        )
    )
    outs = (
        fact[(fact["is_wicket"] == 1) & (fact["player_dismissed_id"].notna())]
        .groupby("player_dismissed_id", as_index=False)
        .agg(dismissals=("is_wicket", "sum"))
        .rename(columns={"player_dismissed_id": "batter_id"})
    )

    merged = dim_player.merge(bat, left_on="player_id", right_on="batter_id", how="inner")
    merged = merged.merge(outs, on="batter_id", how="left")
    merged["dismissals"] = merged["dismissals"].fillna(0).astype(int)
    merged["not_outs"] = merged["innings"] - merged["dismissals"]
    merged["batting_average"] = merged.apply(
        lambda r: round(r["runs"] / r["dismissals"], 2) if r["dismissals"] > 0 else None,
        axis=1,
    )
    merged["strike_rate"] = merged.apply(
        lambda r: round((r["runs"] * 100.0) / r["balls_faced"], 2) if r["balls_faced"] > 0 else 0.0,
        axis=1,
    )
    merged["dense_rank_runs"] = merged["runs"].rank(method="dense", ascending=False).astype(int)
    return merged.sort_values(["runs", "strike_rate"], ascending=[False, False]).reset_index(drop=True)


def compute_bowling_table(fact: pd.DataFrame, dim_player: pd.DataFrame) -> pd.DataFrame:
    """Compute bowling KPIs excluding legbyes/byes from runs conceded and run-outs from wickets."""
    f = fact.copy()
    f["bowler_runs_conceded"] = f["total_runs"].where(
        ~f["extra_type"].isin(["byes", "legbyes", "penalty"]), 0
    )
    bowl = (
        f.groupby("bowler_id", as_index=False)
        .agg(
            matches_bowled=("match_id", "nunique"),
            legal_balls=("is_legal_ball", "sum"),
            runs_conceded=("bowler_runs_conceded", "sum"),
            wickets=("is_bowler_wicket", "sum"),
        )
    )
    merged = dim_player.merge(bowl, left_on="player_id", right_on="bowler_id", how="inner")
    merged["overs_bowled"] = (merged["legal_balls"] / 6.0).round(1)
    merged["economy_rate"] = merged.apply(
        lambda r: round(r["runs_conceded"] / (r["legal_balls"] / 6.0), 2) if r["legal_balls"] > 0 else 0.0,
        axis=1,
    )
    merged["bowling_average"] = merged.apply(
        lambda r: round(r["runs_conceded"] / r["wickets"], 2) if r["wickets"] > 0 else None,
        axis=1,
    )
    merged["dense_rank_wickets"] = merged["wickets"].rank(method="dense", ascending=False).astype(int)
    return merged.sort_values(["wickets", "economy_rate"], ascending=[False, True]).reset_index(drop=True)


def generate_kpis_and_charts() -> dict:
    """Compute summary KPIs, export kpis.json, and save all 5 PNG charts."""
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    dim_season, dim_team, dim_player, dim_match, fact = load_star_schema()

    bat_df = compute_batting_table(fact, dim_player)
    bowl_df = compute_bowling_table(fact, dim_player)

    # Enrich deliveries with season
    fact_season = fact.merge(dim_match[["match_id", "season_id"]], on="match_id", how="left")
    fact_season = fact_season.merge(dim_season[["season_id", "season_year"]], on="season_id", how="left")

    # 5 sample players snapshot
    sample_stats = []
    for name in SAMPLE_5_PLAYERS:
        b_row = bat_df[bat_df["player_name"] == name]
        w_row = bowl_df[bowl_df["player_name"] == name]
        sample_stats.append({
            "player_name": name,
            "innings": int(b_row["innings"].iloc[0]) if not b_row.empty else 0,
            "dismissals": int(b_row["dismissals"].iloc[0]) if not b_row.empty else 0,
            "not_outs": int(b_row["not_outs"].iloc[0]) if not b_row.empty else 0,
            "runs": int(b_row["runs"].iloc[0]) if not b_row.empty else 0,
            "balls_faced": int(b_row["balls_faced"].iloc[0]) if not b_row.empty else 0,
            "batting_average": float(b_row["batting_average"].iloc[0]) if (not b_row.empty and pd.notna(b_row["batting_average"].iloc[0])) else None,
            "strike_rate": float(b_row["strike_rate"].iloc[0]) if not b_row.empty else 0.0,
            "wickets": int(w_row["wickets"].iloc[0]) if not w_row.empty else 0,
            "economy_rate": float(w_row["economy_rate"].iloc[0]) if not w_row.empty else 0.0,
        })

    # Season leaders
    season_bat = (
        fact_season.merge(dim_player[["player_id", "player_name"]], left_on="batter_id", right_on="player_id")
        .groupby(["season_year", "player_name"], as_index=False)["batsman_runs"]
        .sum()
        .sort_values(["season_year", "batsman_runs"], ascending=[True, False])
    )
    orange_caps = season_bat.groupby("season_year", as_index=False).first().to_dict(orient="records")

    season_bowl = (
        fact_season.merge(dim_player[["player_id", "player_name"]], left_on="bowler_id", right_on="player_id")
        .groupby(["season_year", "player_name"], as_index=False)["is_bowler_wicket"]
        .sum()
        .sort_values(["season_year", "is_bowler_wicket"], ascending=[True, False])
    )
    purple_caps = season_bowl.groupby("season_year", as_index=False).first().to_dict(orient="records")

    kpis = {
        "total_matches": int(len(dim_match)),
        "total_seasons": int(len(dim_season)),
        "total_players": int(len(dim_player)),
        "total_deliveries": int(len(fact)),
        "total_runs_scored": int(fact["total_runs"].sum()),
        "total_wickets": int(fact["is_wicket"].sum()),
        "total_sixes": int((fact["batsman_runs"] == 6).sum()),
        "total_fours": int((fact["batsman_runs"] == 4).sum()),
        "overall_run_rate": round(float(fact["total_runs"].sum() * 6.0 / fact["is_legal_ball"].sum()), 2),
        "top_batter": bat_df.iloc[0][["player_name", "runs", "batting_average", "strike_rate"]].to_dict(),
        "top_bowler": bowl_df.iloc[0][["player_name", "wickets", "economy_rate"]].to_dict(),
        "orange_cap_by_season": orange_caps,
        "purple_cap_by_season": purple_caps,
        "sample_5_players": sample_stats,
    }

    (REPORTS_DIR / "kpis.json").write_text(json.dumps(kpis, indent=2), encoding="utf-8")
    print(f"[OK] Saved KPIs -> {REPORTS_DIR / 'kpis.json'}")

    # ------------------------------------------------------------------------
    # Generate High-Res Charts
    # ------------------------------------------------------------------------
    sns.set_theme(style="whitegrid", palette="deep")

    # Chart 1: Top 10 Run Scorers
    top10_bat = bat_df.head(10).sort_values("runs", ascending=True)
    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.barh(top10_bat["player_name"], top10_bat["runs"], color="#1F4E78")
    ax.set_title("Top 10 IPL Run Scorers (2020-2024)", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Total Runs Scored", fontsize=11)
    ax.set_ylabel("Player", fontsize=11)
    for bar, sr in zip(bars, top10_bat["strike_rate"]):
        ax.text(bar.get_width() + 15, bar.get_y() + bar.get_height() / 2,
                f"{int(bar.get_width())} (SR {sr})", va="center", fontsize=9)
    ax.set_xlim(0, top10_bat["runs"].max() * 1.22)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "top_10_run_scorers.png", dpi=180)
    plt.close(fig)

    # Chart 2: Top 10 Wicket Takers
    top10_bowl = bowl_df.head(10).sort_values("wickets", ascending=True)
    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.barh(top10_bowl["player_name"], top10_bowl["wickets"], color="#7030A0")
    ax.set_title("Top 10 IPL Wicket Takers (2020-2024)", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Total Bowler Wickets", fontsize=11)
    ax.set_ylabel("Bowler", fontsize=11)
    for bar, eco in zip(bars, top10_bowl["economy_rate"]):
        ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2,
                f"{int(bar.get_width())} wkts (Econ {eco})", va="center", fontsize=9)
    ax.set_xlim(0, top10_bowl["wickets"].max() * 1.28)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "top_10_wicket_takers.png", dpi=180)
    plt.close(fig)

    # Chart 3: Season-wise Runs Trend for Featured Batters
    featured_batters = ["Virat Kohli", "Rohit Sharma", "MS Dhoni", "Shubman Gill", "Suryakumar Yadav"]
    trend_df = season_bat[season_bat["player_name"].isin(featured_batters)]
    fig, ax = plt.subplots(figsize=(10, 6))
    sns.lineplot(data=trend_df, x="season_year", y="batsman_runs", hue="player_name", marker="o", linewidth=2.4, ax=ax)
    ax.set_title("Season-by-Season Run Progression (Featured Batters)", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("IPL Season", fontsize=11)
    ax.set_ylabel("Total Runs", fontsize=11)
    ax.set_xticks(sorted(dim_season["season_year"].unique()))
    ax.legend(title="Player", bbox_to_anchor=(1.02, 1), loc="upper left")
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "season_run_trends_5_players.png", dpi=180)
    plt.close(fig)

    # Chart 4: Match Phase Run Rate & Wickets
    fact_phase = fact.copy()
    fact_phase["phase"] = pd.cut(
        fact_phase["over_num"],
        bins=[0, 6, 15, 20],
        labels=["Powerplay (1-6)", "Middle (7-15)", "Death (16-20)"],
    )
    phase_agg = (
        fact_phase.groupby("phase", observed=False, as_index=False)
        .agg(
            total_runs=("total_runs", "sum"),
            legal_balls=("is_legal_ball", "sum"),
            wickets=("is_wicket", "sum"),
        )
    )
    phase_agg["run_rate"] = (phase_agg["total_runs"] * 6.0 / phase_agg["legal_balls"]).round(2)

    fig, ax1 = plt.subplots(figsize=(9, 5.5))
    x = range(len(phase_agg))
    bars = ax1.bar(x, phase_agg["run_rate"], width=0.45, color=["#2E75B6", "#ED7D31", "#C00000"], label="Run Rate")
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(phase_agg["phase"], fontsize=11)
    ax1.set_ylabel("Scoring Run Rate (Runs/Over)", fontsize=11)
    ax1.set_title("IPL Scoring Rate & Wickets by Match Phase", fontsize=14, fontweight="bold", pad=12)
    for bar, rr, wkts in zip(bars, phase_agg["run_rate"], phase_agg["wickets"]):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.15,
                 f"RR: {rr}\n({wkts} wkts)", ha="center", va="bottom", fontsize=9.5, fontweight="bold")
    ax1.set_ylim(0, phase_agg["run_rate"].max() * 1.25)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "match_phase_scoring_profile.png", dpi=180)
    plt.close(fig)

    # Chart 5: Team Win Percentage
    team_wins = []
    for _, t in dim_team.iterrows():
        played = int(((dim_match["team1_id"] == t["team_id"]) | (dim_match["team2_id"] == t["team_id"])).sum())
        won = int((dim_match["winner_id"] == t["team_id"]).sum())
        team_wins.append({
            "short_code": t["short_code"],
            "team_name": t["team_name"],
            "played": played,
            "wins": won,
            "win_pct": round((won * 100.0) / played, 1) if played > 0 else 0.0,
        })
    team_df = pd.DataFrame(team_wins).sort_values("win_pct", ascending=True)
    fig, ax = plt.subplots(figsize=(9.5, 5.5))
    bars = ax.barh(team_df["short_code"], team_df["win_pct"], color="#2F855A")
    ax.set_title("Team Win Percentage Across Seasons (2020-2024)", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Win Percentage (%)", fontsize=11)
    ax.set_ylabel("Franchise", fontsize=11)
    for bar, w, p in zip(bars, team_df["wins"], team_df["played"]):
        ax.text(bar.get_width() + 0.8, bar.get_y() + bar.get_height() / 2,
                f"{bar.get_width()}% ({w}/{p})", va="center", fontsize=9.5)
    ax.set_xlim(0, 100)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "team_win_percentage.png", dpi=180)
    plt.close(fig)

    print(f"[OK] Generated 5 PNG charts -> {CHARTS_DIR}")
    return kpis


if __name__ == "__main__":
    generate_kpis_and_charts()
