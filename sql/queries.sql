-- ============================================================================
-- Project No. 21: IPL / Cricket Player Performance Dashboard
-- Analytical SQL Queries (SQLite 3, with Oracle SQL equivalence notes)
-- Covers: JOIN, GROUP BY, CASE, Window Functions (DENSE_RANK, RANK, LAG)
-- ============================================================================

-- QUERY 1: Top 15 Batters - Career Summary (Handles Not-Out Innings & Ties)
-- Oracle note: Replace (f.match_id || '-' || f.inning) with TO_CHAR(f.match_id) || '-' || TO_CHAR(f.inning);
--              Replace COALESCE with NVL if preferred.
WITH innings_dismissals AS (
    SELECT
        player_dismissed_id AS player_id,
        COUNT(*) AS dismissals
    FROM fact_deliveries
    WHERE is_wicket = 1 AND player_dismissed_id IS NOT NULL
    GROUP BY player_dismissed_id
),
batting_stats AS (
    SELECT
        p.player_id,
        p.player_name,
        p.primary_role,
        COUNT(DISTINCT f.match_id || '-' || f.inning) AS innings,
        SUM(f.batsman_runs) AS total_runs,
        SUM(f.is_batter_ball) AS balls_faced,
        SUM(CASE WHEN f.batsman_runs = 4 THEN 1 ELSE 0 END) AS fours,
        SUM(CASE WHEN f.batsman_runs = 6 THEN 1 ELSE 0 END) AS sixes,
        SUM(CASE WHEN f.batsman_runs = 0 AND f.is_batter_ball = 1 THEN 1 ELSE 0 END) AS dot_balls
    FROM fact_deliveries f
    JOIN dim_player p ON f.batter_id = p.player_id
    GROUP BY p.player_id, p.player_name, p.primary_role
)
SELECT
    DENSE_RANK() OVER (ORDER BY b.total_runs DESC) AS dense_rank_runs,
    RANK() OVER (ORDER BY b.total_runs DESC) AS standard_rank_runs,
    b.player_name,
    b.primary_role,
    b.innings,
    COALESCE(d.dismissals, 0) AS dismissals,
    (b.innings - COALESCE(d.dismissals, 0)) AS not_outs,
    b.total_runs,
    b.balls_faced,
    CASE
        WHEN COALESCE(d.dismissals, 0) = 0 THEN NULL
        ELSE ROUND(CAST(b.total_runs AS REAL) / d.dismissals, 2)
    END AS batting_average,
    CASE
        WHEN b.balls_faced = 0 THEN 0.0
        ELSE ROUND((b.total_runs * 100.0) / b.balls_faced, 2)
    END AS strike_rate,
    b.fours,
    b.sixes,
    b.dot_balls
FROM batting_stats b
LEFT JOIN innings_dismissals d ON b.player_id = d.player_id
ORDER BY b.total_runs DESC, strike_rate DESC
LIMIT 15;

-- QUERY 2: Top 15 Bowlers - Career Summary (Legal Balls & Bowler Wickets Only)
SELECT
    DENSE_RANK() OVER (ORDER BY SUM(f.is_bowler_wicket) DESC) AS dense_rank_wickets,
    RANK() OVER (ORDER BY SUM(f.is_bowler_wicket) DESC) AS standard_rank_wickets,
    p.player_name,
    p.primary_role,
    COUNT(DISTINCT f.match_id) AS matches_bowled,
    SUM(f.is_legal_ball) AS legal_balls,
    ROUND(SUM(f.is_legal_ball) / 6.0, 1) AS overs_bowled,
    SUM(CASE WHEN f.extra_type IN ('byes', 'legbyes', 'penalty') THEN 0 ELSE f.total_runs END) AS runs_conceded,
    SUM(f.is_bowler_wicket) AS wickets,
    CASE
        WHEN SUM(f.is_legal_ball) = 0 THEN 0.0
        ELSE ROUND(
            SUM(CASE WHEN f.extra_type IN ('byes', 'legbyes', 'penalty') THEN 0 ELSE f.total_runs END)
            / (SUM(f.is_legal_ball) / 6.0), 2
        )
    END AS economy_rate,
    CASE
        WHEN SUM(f.is_bowler_wicket) = 0 THEN NULL
        ELSE ROUND(
            CAST(SUM(CASE WHEN f.extra_type IN ('byes', 'legbyes', 'penalty') THEN 0 ELSE f.total_runs END) AS REAL)
            / SUM(f.is_bowler_wicket), 2
        )
    END AS bowling_average
FROM fact_deliveries f
JOIN dim_player p ON f.bowler_id = p.player_id
GROUP BY p.player_id, p.player_name, p.primary_role
HAVING SUM(f.is_legal_ball) >= 60
ORDER BY wickets DESC, economy_rate ASC
LIMIT 15;

-- QUERY 3: 5 Sample Players Verification Summary (Batting & Bowling)
-- Verifies exact runs, dismissals, not-outs, batting average, strike rate & wickets
WITH bat AS (
    SELECT
        batter_id AS player_id,
        COUNT(DISTINCT match_id || '-' || inning) AS innings,
        SUM(batsman_runs) AS runs,
        SUM(is_batter_ball) AS balls_faced,
        SUM(CASE WHEN batsman_runs = 4 THEN 1 ELSE 0 END) AS fours,
        SUM(CASE WHEN batsman_runs = 6 THEN 1 ELSE 0 END) AS sixes
    FROM fact_deliveries
    GROUP BY batter_id
),
outs AS (
    SELECT
        player_dismissed_id AS player_id,
        COUNT(*) AS dismissals
    FROM fact_deliveries
    WHERE is_wicket = 1 AND player_dismissed_id IS NOT NULL
    GROUP BY player_dismissed_id
),
bowl AS (
    SELECT
        bowler_id AS player_id,
        SUM(is_legal_ball) AS legal_balls,
        SUM(CASE WHEN extra_type IN ('byes', 'legbyes', 'penalty') THEN 0 ELSE total_runs END) AS runs_conceded,
        SUM(is_bowler_wicket) AS wickets
    FROM fact_deliveries
    GROUP BY bowler_id
)
SELECT
    p.player_name,
    p.primary_role,
    COALESCE(bat.innings, 0) AS innings,
    COALESCE(outs.dismissals, 0) AS dismissals,
    COALESCE(bat.innings, 0) - COALESCE(outs.dismissals, 0) AS not_outs,
    COALESCE(bat.runs, 0) AS total_runs,
    COALESCE(bat.balls_faced, 0) AS balls_faced,
    CASE
        WHEN COALESCE(outs.dismissals, 0) = 0 THEN NULL
        ELSE ROUND(CAST(COALESCE(bat.runs, 0) AS REAL) / outs.dismissals, 2)
    END AS batting_average,
    CASE
        WHEN COALESCE(bat.balls_faced, 0) = 0 THEN 0.0
        ELSE ROUND((COALESCE(bat.runs, 0) * 100.0) / bat.balls_faced, 2)
    END AS strike_rate,
    COALESCE(bowl.wickets, 0) AS wickets,
    CASE
        WHEN COALESCE(bowl.legal_balls, 0) = 0 THEN 0.0
        ELSE ROUND(bowl.runs_conceded / (bowl.legal_balls / 6.0), 2)
    END AS economy_rate
FROM dim_player p
LEFT JOIN bat ON p.player_id = bat.player_id
LEFT JOIN outs ON p.player_id = outs.player_id
LEFT JOIN bowl ON p.player_id = bowl.player_id
WHERE p.player_name IN ('Virat Kohli', 'Rohit Sharma', 'MS Dhoni', 'Jasprit Bumrah', 'Rashid Khan')
ORDER BY total_runs DESC, wickets DESC;

-- QUERY 4: Season-Wise Top Performers (Orange Cap & Purple Cap per Season)
WITH season_bat AS (
    SELECT
        s.season_year,
        p.player_name,
        SUM(f.batsman_runs) AS season_runs,
        SUM(f.is_batter_ball) AS balls_faced,
        ROUND((SUM(f.batsman_runs) * 100.0) / NULLIF(SUM(f.is_batter_ball), 0), 2) AS strike_rate,
        DENSE_RANK() OVER (PARTITION BY s.season_year ORDER BY SUM(f.batsman_runs) DESC) AS bat_rank
    FROM fact_deliveries f
    JOIN dim_match m ON f.match_id = m.match_id
    JOIN dim_season s ON m.season_id = s.season_id
    JOIN dim_player p ON f.batter_id = p.player_id
    GROUP BY s.season_year, p.player_id, p.player_name
)
SELECT
    season_year,
    bat_rank,
    player_name,
    season_runs,
    balls_faced,
    strike_rate
FROM season_bat
WHERE bat_rank <= 3
ORDER BY season_year ASC, bat_rank ASC, strike_rate DESC;

-- QUERY 5: Year-over-Year Player Run Progression using Window Function (LAG)
WITH player_seasons AS (
    SELECT
        p.player_id,
        p.player_name,
        s.season_year,
        SUM(f.batsman_runs) AS season_runs
    FROM fact_deliveries f
    JOIN dim_match m ON f.match_id = m.match_id
    JOIN dim_season s ON m.season_id = s.season_id
    JOIN dim_player p ON f.batter_id = p.player_id
    WHERE p.player_name IN ('Virat Kohli', 'Rohit Sharma', 'MS Dhoni', 'Shubman Gill', 'Suryakumar Yadav')
    GROUP BY p.player_id, p.player_name, s.season_year
)
SELECT
    player_name,
    season_year,
    season_runs,
    LAG(season_runs) OVER (PARTITION BY player_id ORDER BY season_year) AS prev_season_runs,
    season_runs - LAG(season_runs) OVER (PARTITION BY player_id ORDER BY season_year) AS yoy_delta
FROM player_seasons
ORDER BY player_name, season_year;

-- QUERY 6: Match Phase Breakdown (Powerplay vs Middle vs Death Overs) using CASE
SELECT
    CASE
        WHEN f.over_num BETWEEN 1 AND 6  THEN 'Powerplay (1-6)'
        WHEN f.over_num BETWEEN 7 AND 15 THEN 'Middle Overs (7-15)'
        ELSE 'Death Overs (16-20)'
    END AS match_phase,
    COUNT(*) AS total_deliveries,
    SUM(f.is_legal_ball) AS legal_balls,
    SUM(f.total_runs) AS total_runs,
    ROUND((SUM(f.total_runs) * 6.0) / NULLIF(SUM(f.is_legal_ball), 0), 2) AS run_rate,
    SUM(f.is_wicket) AS wickets_fallen,
    SUM(CASE WHEN f.batsman_runs IN (4, 6) THEN 1 ELSE 0 END) AS boundaries
FROM fact_deliveries f
GROUP BY match_phase
ORDER BY MIN(f.over_num);

-- QUERY 7: Team Win Percentage & Toss Decision Impact
SELECT
    t.team_name,
    t.short_code,
    COUNT(m.match_id) AS matches_played,
    SUM(CASE WHEN m.winner_id = t.team_id THEN 1 ELSE 0 END) AS wins,
    ROUND(
        (SUM(CASE WHEN m.winner_id = t.team_id THEN 1 ELSE 0 END) * 100.0) / COUNT(m.match_id),
        2
    ) AS win_pct,
    SUM(CASE WHEN m.toss_winner_id = t.team_id AND m.winner_id = t.team_id THEN 1 ELSE 0 END) AS toss_and_match_wins
FROM dim_team t
JOIN dim_match m ON t.team_id = m.team1_id OR t.team_id = m.team2_id
GROUP BY t.team_id, t.team_name, t.short_code
ORDER BY win_pct DESC, wins DESC;
