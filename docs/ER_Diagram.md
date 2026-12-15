# Star-Schema ER Diagram, Oracle Notes, Power BI Blueprint & Excel Cross-Check

## 1. Star-Schema Entity-Relationship Diagram

```mermaid
erDiagram
    DIM_SEASON ||--o{ DIM_MATCH : "contains"
    DIM_TEAM ||--o{ DIM_MATCH : "plays_as_team1_or_team2"
    DIM_MATCH ||--o{ FACT_DELIVERIES : "has_balls"
    DIM_TEAM ||--o{ FACT_DELIVERIES : "bats_or_bowls"
    DIM_PLAYER ||--o{ FACT_DELIVERIES : "batter_bowler_dismissed"

    DIM_SEASON {
        int season_id PK
        int season_year UK
        string champion_team
    }
    DIM_TEAM {
        int team_id PK
        string team_name UK
        string short_code UK
        string home_city
    }
    DIM_PLAYER {
        int player_id PK
        string player_name UK
        string primary_role
        string batting_style
        string bowling_style
        string nationality
    }
    DIM_MATCH {
        int match_id PK
        int season_id FK
        date match_date
        string venue
        string city
        int team1_id FK
        int team2_id FK
        int toss_winner_id FK
        string toss_decision
        int winner_id FK
        string result_type
        int win_margin
    }
    FACT_DELIVERIES {
        int delivery_id PK
        int match_id FK
        int inning
        int over_num
        int ball_num
        int batting_team_id FK
        int bowling_team_id FK
        int batter_id FK
        int bowler_id FK
        int non_striker_id FK
        int batsman_runs
        int extra_runs
        int total_runs
        string extra_type
        int is_legal_ball
        int is_batter_ball
        int is_wicket
        int is_bowler_wicket
        int player_dismissed_id FK
        string dismissal_kind
    }
```

---

## 2. KPI Definitions & Formulas
1. **Total Runs (Batting):** `SUM(batsman_runs)`
2. **Balls Faced:** `SUM(is_batter_ball)` (excludes `wides`, includes `noballs` and legal deliveries)
3. **Batting Average:** `SUM(batsman_runs) / COUNT(dismissals)` (where `is_wicket = 1` for `player_dismissed_id`; handles not-out innings accurately)
4. **Batting Strike Rate:** `(SUM(batsman_runs) * 100.0) / SUM(is_batter_ball)`
5. **Bowler Wickets:** `SUM(is_bowler_wicket)` (excludes `run out`)
6. **Overs Bowled:** `SUM(is_legal_ball) / 6.0` (excludes `wides` and `noballs`)
7. **Bowling Economy Rate:** `Runs Conceded by Bowler / (SUM(is_legal_ball) / 6.0)` (excludes `byes`, `legbyes`, `penalty`)
8. **Bowling Average:** `Runs Conceded by Bowler / SUM(is_bowler_wicket)`

---

## 3. Power BI Desktop Model & 3-Page Report Blueprint

### Step-by-Step Model Setup
1. Open **Power BI Desktop** -> **Get Data** -> **Text/CSV** and import all 5 files from `data/clean/`: `dim_season.csv`, `dim_team.csv`, `dim_player.csv`, `dim_match.csv`, `fact_deliveries.csv`.
2. In **Model View**, verify/create many-to-one (`*:1`) single-direction relationships:
   * `dim_season[season_id]` -> `dim_match[season_id]`
   * `dim_match[match_id]` -> `fact_deliveries[match_id]`
   * `dim_player[player_id]` -> `fact_deliveries[batter_id]` (Active)
   * `dim_player[player_id]` -> `fact_deliveries[bowler_id]` (Inactive, activated via `USERELATIONSHIP`)
   * `dim_team[team_id]` -> `fact_deliveries[batting_team_id]` (Active)
3. Mark `dim_match[match_date]` as a Date column (`Date` format `YYYY-MM-DD`).

### Core DAX Measures
```dax
Total Runs = SUM(fact_deliveries[batsman_runs])
// Sums runs scored off the bat per delivery.

Balls Faced = SUM(fact_deliveries[is_batter_ball])
// Counts deliveries faced by the batter (excludes wides).

Batting Strike Rate = DIVIDE([Total Runs] * 100, [Balls Faced], 0)
// Runs scored per 100 balls faced.

Dismissals = CALCULATE(COUNTROWS(fact_deliveries), fact_deliveries[is_wicket] = 1, USERELATIONSHIP(dim_player[player_id], fact_deliveries[player_dismissed_id]))
// Counts times the selected player was dismissed across innings.

Batting Average = DIVIDE([Total Runs], [Dismissals], BLANK())
// Runs divided by dismissals, accurately accounting for not-out innings.

Bowler Wickets = CALCULATE(SUM(fact_deliveries[is_bowler_wicket]), USERELATIONSHIP(dim_player[player_id], fact_deliveries[bowler_id]))
// Counts bowler-credited wickets (excludes run-outs).

Bowling Economy =
VAR RunsConceded = CALCULATE(SUM(fact_deliveries[total_runs]), NOT(fact_deliveries[extra_type] IN {"byes", "legbyes", "penalty"}), USERELATIONSHIP(dim_player[player_id], fact_deliveries[bowler_id]))
VAR Overs = CALCULATE(SUM(fact_deliveries[is_legal_ball]), USERELATIONSHIP(dim_player[player_id], fact_deliveries[bowler_id])) / 6
RETURN DIVIDE(RunsConceded, Overs, 0)
// Runs conceded per over bowled.
```

### 3-Page Report Layout
* **Page 1 — Executive Overview:** 5 KPI Cards (Matches, Total Runs, Sixes, Avg Run Rate, Wickets), Season Slicer, Team Slicer, Orange Cap & Purple Cap bar charts, Match Phase run-rate column chart.
* **Page 2 — Player Cards & Leaderboards:** Player Role slicer, Player Card (multi-row KPI card: Runs, Avg, SR, 4s/6s, Wickets, Economy), Batting & Bowling ranked tables with drill-through to Page 3.
* **Page 3 — Player Comparison:** Dual Player slicers (Player A vs Player B), side-by-side KPI cards, Season Runs line chart comparing both players, and phase-wise Strike Rate breakdown.

---

## 4. Excel Cross-Check Guide
* Import `data/clean/fact_deliveries.csv` and `dim_player.csv` using **Data -> Get Data -> From Text/CSV (Power Query)**.
* Cross-check totals using `=SUMIFS(fact_deliveries!K:K, fact_deliveries!H:H, player_id)` for runs and `=COUNTIFS(fact_deliveries!S:S, player_id, fact_deliveries!Q:Q, 1)` for dismissals, verifying 100% parity with `reports/sql_outputs/query_3.csv`.
