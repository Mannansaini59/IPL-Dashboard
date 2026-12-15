-- ============================================================================
-- Project No. 21: IPL / Cricket Player Performance Dashboard
-- Oracle Database 19c/21c Production SQL Script
-- Includes: DDL (Tables & Constraints), Load Instructions, Views & Queries
-- ============================================================================

-- ----------------------------------------------------------------------------
-- SECTION 1: ORACLE DDL (Drop & Create Star Schema)
-- ----------------------------------------------------------------------------
-- Safe re-run drops (ignore ORA-00942 on first run)
BEGIN EXECUTE IMMEDIATE 'DROP VIEW vw_season_batting_leaders'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP VIEW vw_bowling_career'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP VIEW vw_batting_career'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE fact_deliveries CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_match CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_player CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_team CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_season CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/

CREATE TABLE dim_season (
    season_id     NUMBER(10) PRIMARY KEY,
    season_year   NUMBER(4) NOT NULL UNIQUE CHECK (season_year BETWEEN 2008 AND 2030),
    champion_team VARCHAR2(100) NOT NULL
);

CREATE TABLE dim_team (
    team_id    NUMBER(10) PRIMARY KEY,
    team_name  VARCHAR2(100) NOT NULL UNIQUE,
    short_code VARCHAR2(10)  NOT NULL UNIQUE,
    home_city  VARCHAR2(80)  NOT NULL
);

CREATE TABLE dim_player (
    player_id     NUMBER(10) PRIMARY KEY,
    player_name   VARCHAR2(120) NOT NULL UNIQUE,
    primary_role  VARCHAR2(30)  NOT NULL CHECK (primary_role IN ('Batsman', 'Bowler', 'All-Rounder', 'Wicket-Keeper')),
    batting_style VARCHAR2(40)  NOT NULL,
    bowling_style VARCHAR2(60)  NOT NULL,
    nationality   VARCHAR2(60)  NOT NULL
);

CREATE TABLE dim_match (
    match_id       NUMBER(10) PRIMARY KEY,
    season_id      NUMBER(10) NOT NULL,
    match_date     DATE       NOT NULL,
    venue          VARCHAR2(150) NOT NULL,
    city           VARCHAR2(80)  NOT NULL,
    team1_id       NUMBER(10) NOT NULL,
    team2_id       NUMBER(10) NOT NULL,
    toss_winner_id NUMBER(10) NOT NULL,
    toss_decision  VARCHAR2(10) NOT NULL CHECK (toss_decision IN ('bat', 'field')),
    winner_id      NUMBER(10),
    result_type    VARCHAR2(20) NOT NULL CHECK (result_type IN ('runs', 'wickets', 'tie', 'no result')),
    win_margin     NUMBER(5) DEFAULT 0 CHECK (win_margin >= 0),
    CONSTRAINT fk_match_season      FOREIGN KEY (season_id)      REFERENCES dim_season(season_id),
    CONSTRAINT fk_match_team1       FOREIGN KEY (team1_id)       REFERENCES dim_team(team_id),
    CONSTRAINT fk_match_team2       FOREIGN KEY (team2_id)       REFERENCES dim_team(team_id),
    CONSTRAINT fk_match_toss_winner FOREIGN KEY (toss_winner_id) REFERENCES dim_team(team_id),
    CONSTRAINT fk_match_winner      FOREIGN KEY (winner_id)      REFERENCES dim_team(team_id)
);

CREATE TABLE fact_deliveries (
    delivery_id         NUMBER(12) PRIMARY KEY,
    match_id            NUMBER(10) NOT NULL,
    inning              NUMBER(1)  NOT NULL CHECK (inning IN (1, 2)),
    over_num            NUMBER(2)  NOT NULL CHECK (over_num BETWEEN 1 AND 20),
    ball_num            NUMBER(2)  NOT NULL CHECK (ball_num BETWEEN 1 AND 12),
    batting_team_id     NUMBER(10) NOT NULL,
    bowling_team_id     NUMBER(10) NOT NULL,
    batter_id           NUMBER(10) NOT NULL,
    bowler_id           NUMBER(10) NOT NULL,
    non_striker_id      NUMBER(10) NOT NULL,
    batsman_runs        NUMBER(2)  NOT NULL CHECK (batsman_runs BETWEEN 0 AND 6),
    extra_runs          NUMBER(2)  DEFAULT 0 NOT NULL CHECK (extra_runs >= 0),
    total_runs          NUMBER(2)  NOT NULL CHECK (total_runs >= 0),
    extra_type          VARCHAR2(20) NOT NULL CHECK (extra_type IN ('none', 'wides', 'noballs', 'byes', 'legbyes', 'penalty')),
    is_legal_ball       NUMBER(1)  NOT NULL CHECK (is_legal_ball IN (0, 1)),
    is_batter_ball      NUMBER(1)  NOT NULL CHECK (is_batter_ball IN (0, 1)),
    is_wicket           NUMBER(1)  NOT NULL CHECK (is_wicket IN (0, 1)),
    is_bowler_wicket    NUMBER(1)  NOT NULL CHECK (is_bowler_wicket IN (0, 1)),
    player_dismissed_id NUMBER(10),
    dismissal_kind      VARCHAR2(40) NOT NULL,
    CONSTRAINT fk_del_match     FOREIGN KEY (match_id)            REFERENCES dim_match(match_id),
    CONSTRAINT fk_del_bat_team  FOREIGN KEY (batting_team_id)     REFERENCES dim_team(team_id),
    CONSTRAINT fk_del_bowl_team FOREIGN KEY (bowling_team_id)     REFERENCES dim_team(team_id),
    CONSTRAINT fk_del_batter    FOREIGN KEY (batter_id)           REFERENCES dim_player(player_id),
    CONSTRAINT fk_del_bowler    FOREIGN KEY (bowler_id)           REFERENCES dim_player(player_id),
    CONSTRAINT fk_del_nonstrik  FOREIGN KEY (non_striker_id)      REFERENCES dim_player(player_id),
    CONSTRAINT fk_del_dismissed FOREIGN KEY (player_dismissed_id) REFERENCES dim_player(player_id)
);

CREATE INDEX idx_ora_fact_match   ON fact_deliveries(match_id);
CREATE INDEX idx_ora_fact_batter  ON fact_deliveries(batter_id);
CREATE INDEX idx_ora_fact_bowler  ON fact_deliveries(bowler_id);
CREATE INDEX idx_ora_match_season ON dim_match(season_id);

-- ----------------------------------------------------------------------------
-- SECTION 2: DATA LOAD (SQL*Loader Control File Reference / Python oracledb)
-- ----------------------------------------------------------------------------
/*
Example SQL*Loader command for loading cleaned CSVs from data/clean/:
  sqlldr userid=ipl_user/password@ORCLPDB1 control=load_deliveries.ctl log=load_deliveries.log

Sample load_deliveries.ctl:
  OPTIONS (SKIP=1)
  LOAD DATA
  INFILE 'data/clean/fact_deliveries.csv'
  INTO TABLE fact_deliveries
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
  TRAILING NULLCOLS
  (delivery_id, match_id, inning, over_num, ball_num, batting_team_id, bowling_team_id,
   batter_id, bowler_id, non_striker_id, batsman_runs, extra_runs, total_runs, extra_type,
   is_legal_ball, is_batter_ball, is_wicket, is_bowler_wicket, player_dismissed_id, dismissal_kind)
*/

-- ----------------------------------------------------------------------------
-- SECTION 3: ANALYTICAL VIEWS (Batting, Bowling & Season Leaders)
-- ----------------------------------------------------------------------------

-- View 1: Career Batting Aggregates (handles Not-Out innings properly!)
CREATE OR REPLACE VIEW vw_batting_career AS
WITH innings_dismissals AS (
    SELECT
        player_dismissed_id AS player_id,
        COUNT(*) AS times_dismissed
    FROM fact_deliveries
    WHERE is_wicket = 1 AND player_dismissed_id IS NOT NULL
    GROUP BY player_dismissed_id
),
batting_agg AS (
    SELECT
        p.player_id,
        p.player_name,
        p.primary_role,
        COUNT(DISTINCT f.match_id || '-' || f.inning) AS innings_played,
        SUM(f.batsman_runs) AS total_runs,
        SUM(f.is_batter_ball) AS balls_faced,
        SUM(CASE WHEN f.batsman_runs = 4 THEN 1 ELSE 0 END) AS fours,
        SUM(CASE WHEN f.batsman_runs = 6 THEN 1 ELSE 0 END) AS sixes
    FROM fact_deliveries f
    JOIN dim_player p ON f.batter_id = p.player_id
    GROUP BY p.player_id, p.player_name, p.primary_role
)
SELECT
    b.player_id,
    b.player_name,
    b.primary_role,
    b.innings_played,
    NVL(d.times_dismissed, 0) AS dismissals,
    (b.innings_played - NVL(d.times_dismissed, 0)) AS not_outs,
    b.total_runs,
    b.balls_faced,
    b.fours,
    b.sixes,
    CASE
        WHEN NVL(d.times_dismissed, 0) = 0 THEN NULL
        ELSE ROUND(b.total_runs / d.times_dismissed, 2)
    END AS batting_average,
    CASE
        WHEN b.balls_faced = 0 THEN 0
        ELSE ROUND((b.total_runs * 100.0) / b.balls_faced, 2)
    END AS strike_rate,
    DENSE_RANK() OVER (ORDER BY b.total_runs DESC) AS run_rank_dense,
    RANK()       OVER (ORDER BY b.total_runs DESC) AS run_rank_standard
FROM batting_agg b
LEFT JOIN innings_dismissals d ON b.player_id = d.player_id;

-- View 2: Career Bowling Aggregates (legal balls & bowler-credited wickets only)
CREATE OR REPLACE VIEW vw_bowling_career AS
SELECT
    p.player_id,
    p.player_name,
    p.primary_role,
    COUNT(DISTINCT f.match_id) AS matches_bowled,
    SUM(f.is_legal_ball) AS legal_balls,
    ROUND(SUM(f.is_legal_ball) / 6.0, 1) AS overs_bowled,
    SUM(CASE WHEN f.extra_type IN ('byes', 'legbyes', 'penalty') THEN 0 ELSE f.total_runs END) AS runs_conceded,
    SUM(f.is_bowler_wicket) AS wickets,
    CASE
        WHEN SUM(f.is_legal_ball) = 0 THEN 0
        ELSE ROUND(
            SUM(CASE WHEN f.extra_type IN ('byes', 'legbyes', 'penalty') THEN 0 ELSE f.total_runs END)
            / (SUM(f.is_legal_ball) / 6.0), 2
        )
    END AS economy_rate,
    CASE
        WHEN SUM(f.is_bowler_wicket) = 0 THEN NULL
        ELSE ROUND(
            SUM(CASE WHEN f.extra_type IN ('byes', 'legbyes', 'penalty') THEN 0 ELSE f.total_runs END)
            / SUM(f.is_bowler_wicket), 2
        )
    END AS bowling_average,
    DENSE_RANK() OVER (ORDER BY SUM(f.is_bowler_wicket) DESC) AS wicket_rank_dense
FROM fact_deliveries f
JOIN dim_player p ON f.bowler_id = p.player_id
GROUP BY p.player_id, p.player_name, p.primary_role;

-- View 3: Season Top Batting Performers with YoY Run Difference (LAG)
CREATE OR REPLACE VIEW vw_season_batting_leaders AS
WITH season_runs AS (
    SELECT
        s.season_year,
        p.player_id,
        p.player_name,
        SUM(f.batsman_runs) AS season_runs,
        SUM(f.is_batter_ball) AS balls_faced,
        ROUND((SUM(f.batsman_runs) * 100.0) / NULLIF(SUM(f.is_batter_ball), 0), 2) AS strike_rate
    FROM fact_deliveries f
    JOIN dim_match  m ON f.match_id = m.match_id
    JOIN dim_season s ON m.season_id = s.season_id
    JOIN dim_player p ON f.batter_id = p.player_id
    GROUP BY s.season_year, p.player_id, p.player_name
)
SELECT
    season_year,
    player_name,
    season_runs,
    balls_faced,
    strike_rate,
    LAG(season_runs) OVER (PARTITION BY player_id ORDER BY season_year) AS prev_season_runs,
    season_runs - LAG(season_runs) OVER (PARTITION BY player_id ORDER BY season_year) AS yoy_run_change,
    DENSE_RANK() OVER (PARTITION BY season_year ORDER BY season_runs DESC) AS season_rank
FROM season_runs;

-- ----------------------------------------------------------------------------
-- SECTION 4: SAMPLE ORACLE VERIFICATION QUERIES
-- ----------------------------------------------------------------------------
-- Top 10 Run Scorers (handling ties via DENSE_RANK)
SELECT * FROM vw_batting_career WHERE run_rank_dense <= 10 ORDER BY total_runs DESC, strike_rate DESC;

-- Top 10 Wicket Takers
SELECT * FROM vw_bowling_career WHERE wicket_rank_dense <= 10 ORDER BY wickets DESC, economy_rate ASC;

-- Season Orange Cap Race (Rank 1 per Season)
SELECT season_year, player_name, season_runs, strike_rate, yoy_run_change
FROM vw_season_batting_leaders
WHERE season_rank = 1
ORDER BY season_year;
