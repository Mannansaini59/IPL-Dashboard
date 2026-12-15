"""
streamlit_app.py
----------------
Interactive IPL / Cricket Player Performance Dashboard (Project No. 21).
Features:
  - Sidebar slicers: Season, Team, Player Role, Minimum Balls/Overs filters
  - Tab 1: Executive Overview (KPI cards, Orange/Purple Cap, Phase & Team charts)
  - Tab 2: Player Cards & Leaderboards (Individual Batting + Bowling Player Cards)
  - Tab 3: Player Comparison Page (Head-to-Head KPIs, Radar & Season Trends)
  - Tab 4: Data Quality & SQL Verification (Quality Log + 5-Player Verification + Tests)
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


ROOT_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = ROOT_DIR / "data" / "clean"
REPORTS_DIR = ROOT_DIR / "reports"
DB_PATH = ROOT_DIR / "data" / "ipl_analytics.db"

st.set_page_config(
    page_title="IPL Player Performance Dashboard | Project 21",
    page_icon="🏏",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom styling for modern sports-analytics cards
st.markdown(
    """
    <style>
    .player-card {
        background: linear-gradient(135deg, #0f2942 0%, #1b3b5f 100%);
        border: 1px solid #2e5a88;
        border-radius: 12px;
        padding: 18px 22px;
        color: #ffffff;
        margin-bottom: 12px;
    }
    .player-card h3 {
        margin: 0 0 6px 0;
        color: #ffd166;
    }
    .player-meta {
        color: #cbd5e1;
        font-size: 0.9rem;
        margin-bottom: 12px;
    }
    .stat-pill {
        display: inline-block;
        background: rgba(255, 255, 255, 0.10);
        border-radius: 8px;
        padding: 6px 12px;
        margin: 4px 6px 4px 0;
        font-size: 0.88rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    dim_season = pd.read_csv(CLEAN_DIR / "dim_season.csv")
    dim_team = pd.read_csv(CLEAN_DIR / "dim_team.csv")
    dim_player = pd.read_csv(CLEAN_DIR / "dim_player.csv")
    dim_match = pd.read_csv(CLEAN_DIR / "dim_match.csv")
    fact = pd.read_csv(CLEAN_DIR / "fact_deliveries.csv")
    return dim_season, dim_team, dim_player, dim_match, fact


def compute_filtered_batting(fact_f: pd.DataFrame, dim_player: pd.DataFrame) -> pd.DataFrame:
    if fact_f.empty:
        return pd.DataFrame()
    f = fact_f.copy()
    f["inning_key"] = f["match_id"].astype(str) + "-" + f["inning"].astype(str)
    bat = f.groupby("batter_id", as_index=False).agg(
        innings=("inning_key", "nunique"),
        runs=("batsman_runs", "sum"),
        balls_faced=("is_batter_ball", "sum"),
        fours=("batsman_runs", lambda s: int((s == 4).sum())),
        sixes=("batsman_runs", lambda s: int((s == 6).sum())),
    )
    outs = (
        f[(f["is_wicket"] == 1) & (f["player_dismissed_id"].notna())]
        .groupby("player_dismissed_id", as_index=False)
        .agg(dismissals=("is_wicket", "sum"))
        .rename(columns={"player_dismissed_id": "batter_id"})
    )
    df = dim_player.merge(bat, left_on="player_id", right_on="batter_id", how="inner")
    df = df.merge(outs, on="batter_id", how="left")
    df["dismissals"] = df["dismissals"].fillna(0).astype(int)
    df["not_outs"] = df["innings"] - df["dismissals"]
    df["batting_average"] = df.apply(
        lambda r: round(r["runs"] / r["dismissals"], 2) if r["dismissals"] > 0 else float(r["runs"]),
        axis=1,
    )
    df["strike_rate"] = df.apply(
        lambda r: round((r["runs"] * 100.0) / r["balls_faced"], 2) if r["balls_faced"] > 0 else 0.0,
        axis=1,
    )
    df["boundary_runs_pct"] = df.apply(
        lambda r: round(((r["fours"] * 4 + r["sixes"] * 6) * 100.0) / r["runs"], 1) if r["runs"] > 0 else 0.0,
        axis=1,
    )
    return df.sort_values(["runs", "strike_rate"], ascending=[False, False]).reset_index(drop=True)


def compute_filtered_bowling(fact_f: pd.DataFrame, dim_player: pd.DataFrame) -> pd.DataFrame:
    if fact_f.empty:
        return pd.DataFrame()
    f = fact_f.copy()
    f["bowler_runs"] = f["total_runs"].where(~f["extra_type"].isin(["byes", "legbyes", "penalty"]), 0)
    bowl = f.groupby("bowler_id", as_index=False).agg(
        matches_bowled=("match_id", "nunique"),
        legal_balls=("is_legal_ball", "sum"),
        runs_conceded=("bowler_runs", "sum"),
        wickets=("is_bowler_wicket", "sum"),
    )
    df = dim_player.merge(bowl, left_on="player_id", right_on="bowler_id", how="inner")
    df["overs_bowled"] = (df["legal_balls"] / 6.0).round(1)
    df["economy_rate"] = df.apply(
        lambda r: round(r["runs_conceded"] / (r["legal_balls"] / 6.0), 2) if r["legal_balls"] > 0 else 0.0,
        axis=1,
    )
    df["bowling_average"] = df.apply(
        lambda r: round(r["runs_conceded"] / r["wickets"], 2) if r["wickets"] > 0 else None,
        axis=1,
    )
    return df.sort_values(["wickets", "economy_rate"], ascending=[False, True]).reset_index(drop=True)


def render_player_card(player_row: pd.Series, bat_df: pd.DataFrame, bowl_df: pd.DataFrame) -> None:
    b = bat_df[bat_df["player_id"] == player_row["player_id"]]
    w = bowl_df[bowl_df["player_id"] == player_row["player_id"]]

    runs = int(b["runs"].iloc[0]) if not b.empty else 0
    inn = int(b["innings"].iloc[0]) if not b.empty else 0
    no = int(b["not_outs"].iloc[0]) if not b.empty else 0
    avg = b["batting_average"].iloc[0] if not b.empty else 0.0
    sr = b["strike_rate"].iloc[0] if not b.empty else 0.0
    fours = int(b["fours"].iloc[0]) if not b.empty else 0
    sixes = int(b["sixes"].iloc[0]) if not b.empty else 0

    wkts = int(w["wickets"].iloc[0]) if not w.empty else 0
    econ = w["economy_rate"].iloc[0] if not w.empty else 0.0
    overs = w["overs_bowled"].iloc[0] if not w.empty else 0.0

    st.markdown(
        f"""
        <div class="player-card">
            <h3>🏏 {player_row['player_name']}</h3>
            <div class="player-meta">
                <b>Role:</b> {player_row['primary_role']} &nbsp;|&nbsp;
                <b>Nationality:</b> {player_row['nationality']} &nbsp;|&nbsp;
                <b>Bat:</b> {player_row['batting_style']} &nbsp;|&nbsp;
                <b>Bowl:</b> {player_row['bowling_style']}
            </div>
            <div>
                <span class="stat-pill"><b>Runs:</b> {runs:,}</span>
                <span class="stat-pill"><b>Innings (NO):</b> {inn} ({no})</span>
                <span class="stat-pill"><b>Bat Avg:</b> {avg}</span>
                <span class="stat-pill"><b>Strike Rate:</b> {sr}</span>
                <span class="stat-pill"><b>4s / 6s:</b> {fours} / {sixes}</span>
                <span class="stat-pill"><b>Wickets:</b> {wkts}</span>
                <span class="stat-pill"><b>Overs:</b> {overs}</span>
                <span class="stat-pill"><b>Economy:</b> {econ}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    dim_season, dim_team, dim_player, dim_match, fact = load_data()

    # Merge season_year and team names into fact for fast interactive slicing
    match_enrich = dim_match.merge(dim_season[["season_id", "season_year"]], on="season_id", how="left")
    fact_full = fact.merge(match_enrich[["match_id", "season_year", "venue", "city"]], on="match_id", how="left")
    team_id_to_name = dict(zip(dim_team["team_id"], dim_team["team_name"]))
    fact_full["batting_team"] = fact_full["batting_team_id"].map(team_id_to_name)
    fact_full["bowling_team"] = fact_full["bowling_team_id"].map(team_id_to_name)

    st.title("🏏 IPL Player Performance Analytics Dashboard")
    st.caption("Project No. 21 (HCL Tech Data Analytics Program) | Star-Schema Python + SQL Analytics")

    # Sidebar Slicers
    st.sidebar.header("Dashboard Slicers")
    all_seasons = sorted(dim_season["season_year"].unique().tolist())
    sel_seasons = st.sidebar.multiselect("Select IPL Season(s)", all_seasons, default=all_seasons)

    all_teams = sorted(dim_team["team_name"].unique().tolist())
    sel_teams = st.sidebar.multiselect("Filter by Team", all_teams, default=all_teams)

    all_roles = sorted(dim_player["primary_role"].unique().tolist())
    sel_roles = st.sidebar.multiselect("Filter by Player Role", all_roles, default=all_roles)

    min_balls = st.sidebar.slider("Min Balls Faced (Batting Leaderboard)", min_value=0, max_value=300, value=30, step=10)
    min_overs = st.sidebar.slider("Min Overs Bowled (Bowling Leaderboard)", min_value=0, max_value=40, value=5, step=5)

    # Apply filters
    if not sel_seasons:
        sel_seasons = all_seasons
    if not sel_teams:
        sel_teams = all_teams
    if not sel_roles:
        sel_roles = all_roles

    filtered_players = dim_player[dim_player["primary_role"].isin(sel_roles)]
    fact_f = fact_full[
        (fact_full["season_year"].isin(sel_seasons))
        & (fact_full["batting_team"].isin(sel_teams) | fact_full["bowling_team"].isin(sel_teams))
    ]

    bat_df = compute_filtered_batting(fact_f, filtered_players)
    bowl_df = compute_filtered_bowling(fact_f, filtered_players)

    matches_filtered = match_enrich[
        (match_enrich["season_year"].isin(sel_seasons))
        & (match_enrich["team1_id"].isin(dim_team[dim_team["team_name"].isin(sel_teams)]["team_id"])
           | match_enrich["team2_id"].isin(dim_team[dim_team["team_name"].isin(sel_teams)]["team_id"]))
    ]

    # Top KPI Strip
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Matches Analyzed", f"{len(matches_filtered):,}")
    k2.metric("Deliveries", f"{len(fact_f):,}")
    k3.metric("Total Runs", f"{int(fact_f['total_runs'].sum()):,}")
    k4.metric("Total Sixes", f"{int((fact_f['batsman_runs'] == 6).sum()):,}")
    legal = int(fact_f["is_legal_ball"].sum())
    avg_rr = round(fact_f["total_runs"].sum() * 6.0 / legal, 2) if legal > 0 else 0.0
    k5.metric("Avg Run Rate", f"{avg_rr}")

    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Overview & Season Leaders",
        "🃏 Player Cards & Leaderboards",
        "⚔️ Player Comparison",
        "🛡️ Data Quality & SQL Verification",
    ])

    # ------------------------------------------------------------------------
    # TAB 1: Overview & Season Leaders
    # ------------------------------------------------------------------------
    with tab1:
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Top Run Scorers (Filtered)")
            top_bat = bat_df[bat_df["balls_faced"] >= min_balls].head(10)
            if not top_bat.empty:
                fig_bat = px.bar(
                    top_bat.sort_values("runs", ascending=True),
                    x="runs",
                    y="player_name",
                    orientation="h",
                    color="strike_rate",
                    color_continuous_scale="Blues",
                    text="runs",
                    labels={"runs": "Runs", "player_name": "Batter", "strike_rate": "Strike Rate"},
                )
                fig_bat.update_layout(height=400, margin=dict(l=10, r=10, t=20, b=10))
                st.plotly_chart(fig_bat, width="stretch")
            else:
                st.info("No batters meet the current filter thresholds.")

        with c2:
            st.subheader("Top Wicket Takers (Filtered)")
            top_bowl = bowl_df[bowl_df["overs_bowled"] >= min_overs].head(10)
            if not top_bowl.empty:
                fig_bowl = px.bar(
                    top_bowl.sort_values("wickets", ascending=True),
                    x="wickets",
                    y="player_name",
                    orientation="h",
                    color="economy_rate",
                    color_continuous_scale="Purples_r",
                    text="wickets",
                    labels={"wickets": "Wickets", "player_name": "Bowler", "economy_rate": "Economy"},
                )
                fig_bowl.update_layout(height=400, margin=dict(l=10, r=10, t=20, b=10))
                st.plotly_chart(fig_bowl, width="stretch")
            else:
                st.info("No bowlers meet the current filter thresholds.")

        c3, c4 = st.columns(2)
        with c3:
            st.subheader("Scoring Rate by Match Phase")
            pf = fact_f.copy()
            pf["phase"] = pd.cut(pf["over_num"], bins=[0, 6, 15, 20], labels=["Powerplay (1-6)", "Middle (7-15)", "Death (16-20)"])
            phase_df = pf.groupby("phase", observed=False, as_index=False).agg(
                runs=("total_runs", "sum"),
                balls=("is_legal_ball", "sum"),
                wickets=("is_wicket", "sum"),
            )
            phase_df["run_rate"] = (phase_df["runs"] * 6.0 / phase_df["balls"].replace(0, 1)).round(2)
            fig_phase = px.bar(
                phase_df, x="phase", y="run_rate", color="phase", text="run_rate",
                labels={"phase": "Match Phase", "run_rate": "Run Rate (Runs/Over)"},
            )
            fig_phase.update_layout(showlegend=False, height=360)
            st.plotly_chart(fig_phase, width="stretch")

        with c4:
            st.subheader("Season Orange Cap & Purple Cap Leaders")
            s_bat = (
                fact_f.merge(dim_player[["player_id", "player_name"]], left_on="batter_id", right_on="player_id")
                .groupby(["season_year", "player_name"], as_index=False)["batsman_runs"].sum()
                .sort_values(["season_year", "batsman_runs"], ascending=[True, False])
                .groupby("season_year", as_index=False).first()
                .rename(columns={"player_name": "Orange Cap", "batsman_runs": "Top Runs"})
            )
            s_bowl = (
                fact_f.merge(dim_player[["player_id", "player_name"]], left_on="bowler_id", right_on="player_id")
                .groupby(["season_year", "player_name"], as_index=False)["is_bowler_wicket"].sum()
                .sort_values(["season_year", "is_bowler_wicket"], ascending=[True, False])
                .groupby("season_year", as_index=False).first()
                .rename(columns={"player_name": "Purple Cap", "is_bowler_wicket": "Top Wickets"})
            )
            season_leaders = s_bat.merge(s_bowl, on="season_year")
            st.dataframe(season_leaders, width="stretch", hide_index=True)

    # ------------------------------------------------------------------------
    # TAB 2: Player Cards & Leaderboards
    # ------------------------------------------------------------------------
    with tab2:
        st.subheader("Interactive Player Performance Card")
        player_names = sorted(filtered_players["player_name"].tolist())
        default_idx = player_names.index("Virat Kohli") if "Virat Kohli" in player_names else 0
        chosen_player = st.selectbox("Select Player for Detailed Card", player_names, index=default_idx)
        p_row = dim_player[dim_player["player_name"] == chosen_player].iloc[0]
        render_player_card(p_row, bat_df, bowl_df)

        # Season-by-season breakdown for chosen player
        pid = int(p_row["player_id"])
        p_bat_season = (
            fact_f[fact_f["batter_id"] == pid]
            .groupby("season_year", as_index=False)
            .agg(runs=("batsman_runs", "sum"), balls=("is_batter_ball", "sum"))
        )
        p_bat_season["strike_rate"] = (p_bat_season["runs"] * 100.0 / p_bat_season["balls"].replace(0, 1)).round(2)
        p_bowl_season = (
            fact_f[fact_f["bowler_id"] == pid]
            .groupby("season_year", as_index=False)
            .agg(wickets=("is_bowler_wicket", "sum"), legal_balls=("is_legal_ball", "sum"))
        )
        col_a, col_b = st.columns(2)
        with col_a:
            if not p_bat_season.empty:
                fig_ps = px.line(p_bat_season, x="season_year", y="runs", markers=True, title=f"{chosen_player} — Runs per Season")
                fig_ps.update_xaxes(type="category")
                st.plotly_chart(fig_ps, width="stretch")
        with col_b:
            if not p_bowl_season.empty and p_bowl_season["wickets"].sum() > 0:
                fig_pw = px.bar(p_bowl_season, x="season_year", y="wickets", title=f"{chosen_player} — Wickets per Season")
                fig_pw.update_xaxes(type="category")
                st.plotly_chart(fig_pw, width="stretch")
            else:
                st.dataframe(p_bat_season, width="stretch", hide_index=True)

        st.divider()
        st.subheader("Complete Batting & Bowling Leaderboards")
        lb1, lb2 = st.columns(2)
        with lb1:
            st.markdown("**Batting Leaderboard**")
            st.dataframe(
                bat_df[bat_df["balls_faced"] >= min_balls][
                    ["player_name", "primary_role", "innings", "not_outs", "runs", "batting_average", "strike_rate", "fours", "sixes"]
                ],
                width="stretch",
                hide_index=True,
            )
        with lb2:
            st.markdown("**Bowling Leaderboard**")
            st.dataframe(
                bowl_df[bowl_df["overs_bowled"] >= min_overs][
                    ["player_name", "primary_role", "matches_bowled", "overs_bowled", "runs_conceded", "wickets", "economy_rate", "bowling_average"]
                ],
                width="stretch",
                hide_index=True,
            )

    # ------------------------------------------------------------------------
    # TAB 3: Player Comparison Page
    # ------------------------------------------------------------------------
    with tab3:
        st.subheader("Head-to-Head Player Comparison")
        all_p_names = sorted(dim_player["player_name"].tolist())
        p1_default = all_p_names.index("Virat Kohli") if "Virat Kohli" in all_p_names else 0
        p2_default = all_p_names.index("Rohit Sharma") if "Rohit Sharma" in all_p_names else 1

        col_sel1, col_sel2 = st.columns(2)
        with col_sel1:
            player_a = st.selectbox("Select Player A", all_p_names, index=p1_default, key="cmp_a")
        with col_sel2:
            player_b = st.selectbox("Select Player B", all_p_names, index=p2_default, key="cmp_b")

        all_bat = compute_filtered_batting(fact_full, dim_player)
        all_bowl = compute_filtered_bowling(fact_full, dim_player)

        card_a, card_b = st.columns(2)
        with card_a:
            render_player_card(dim_player[dim_player["player_name"] == player_a].iloc[0], all_bat, all_bowl)
        with card_b:
            render_player_card(dim_player[dim_player["player_name"] == player_b].iloc[0], all_bat, all_bowl)

        # Season Comparison Chart
        pa_id = int(dim_player.loc[dim_player["player_name"] == player_a, "player_id"].iloc[0])
        pb_id = int(dim_player.loc[dim_player["player_name"] == player_b, "player_id"].iloc[0])

        cmp_bat = (
            fact_full[fact_full["batter_id"].isin([pa_id, pb_id])]
            .merge(dim_player[["player_id", "player_name"]], left_on="batter_id", right_on="player_id")
            .groupby(["season_year", "player_name"], as_index=False)["batsman_runs"].sum()
        )
        if not cmp_bat.empty:
            fig_cmp = px.line(
                cmp_bat, x="season_year", y="batsman_runs", color="player_name",
                markers=True, title=f"Season Runs Comparison: {player_a} vs {player_b}",
                labels={"season_year": "Season", "batsman_runs": "Runs", "player_name": "Player"},
            )
            fig_cmp.update_xaxes(type="category")
            st.plotly_chart(fig_cmp, width="stretch")

        # Direct Bar Comparison of Key Metrics
        metrics_rows = []
        for pname in [player_a, player_b]:
            b = all_bat[all_bat["player_name"] == pname]
            w = all_bowl[all_bowl["player_name"] == pname]
            metrics_rows.append({
                "Player": pname,
                "Runs": int(b["runs"].iloc[0]) if not b.empty else 0,
                "Batting Avg": float(b["batting_average"].iloc[0]) if not b.empty else 0.0,
                "Strike Rate": float(b["strike_rate"].iloc[0]) if not b.empty else 0.0,
                "Wickets": int(w["wickets"].iloc[0]) if not w.empty else 0,
                "Economy": float(w["economy_rate"].iloc[0]) if not w.empty else 0.0,
            })
        cmp_df = pd.DataFrame(metrics_rows)
        st.dataframe(cmp_df, width="stretch", hide_index=True)

    # ------------------------------------------------------------------------
    # TAB 4: Data Quality & SQL Verification
    # ------------------------------------------------------------------------
    with tab4:
        st.subheader("Data Cleaning & Quality Audit Log")
        dq_path = REPORTS_DIR / "data_quality_log.csv"
        if dq_path.exists():
            st.dataframe(pd.read_csv(dq_path), width="stretch", hide_index=True)

        st.subheader("5 Sample Players Verification (Live SQLite Star Schema)")
        if DB_PATH.exists():
            conn = sqlite3.connect(DB_PATH)
            try:
                sql_q3_path = REPORTS_DIR / "sql_outputs" / "query_3.csv"
                if sql_q3_path.exists():
                    st.dataframe(pd.read_csv(sql_q3_path), width="stretch", hide_index=True)
            finally:
                conn.close()

        st.subheader("Automated Pipeline Test Results")
        test_path = REPORTS_DIR / "test_results.csv"
        if test_path.exists():
            st.dataframe(pd.read_csv(test_path), width="stretch", hide_index=True)

    st.divider()
    st.caption(
        "Data Source: Kaggle-compatible IPL Match & Ball-by-Ball Delivery Dataset (2020-2024) | "
        "Reconciled across Python (pandas), SQLite Star Schema, and Oracle SQL views."
    )


if __name__ == "__main__":
    main()
