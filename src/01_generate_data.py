"""
01_generate_data.py
-------------------
Generates a realistic, Kaggle-IPL-schema-compatible dataset (matches.csv &
deliveries.csv) across 5 IPL seasons (2020-2024) with a fixed random seed (42),
and intentionally injects realistic data-quality defects for the cleaning pipeline
to detect, repair, and log:
  1. Duplicate delivery rows & duplicate match rows
  2. Inconsistent team names & extra whitespace / mixed casing in player names
  3. Missing `ball` values (missing balls data test case)
  4. Missing `extra_type`, `dismissal_kind`, and `city` fields
  5. Invalid negative runs & impossible runs (> 6)
  6. Out-of-range over numbers (0 or 25)
  7. Inconsistent date formats (DD-MM-YYYY, YYYY/MM/DD, YYYY-MM-DD)

Note: If real Kaggle `matches.csv` and `deliveries.csv` are placed in `data/raw/`
with `--use-existing`, the downstream pipeline works identically on Kaggle files.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"

TEAMS = [
    ("Mumbai Indians", "MI", "Mumbai", "Wankhede Stadium"),
    ("Chennai Super Kings", "CSK", "Chennai", "MA Chidambaram Stadium"),
    ("Royal Challengers Bengaluru", "RCB", "Bengaluru", "M Chinnaswamy Stadium"),
    ("Kolkata Knight Riders", "KKR", "Kolkata", "Eden Gardens"),
    ("Gujarat Titans", "GT", "Ahmedabad", "Narendra Modi Stadium"),
    ("Rajasthan Royals", "RR", "Jaipur", "Sawai Mansingh Stadium"),
    ("Delhi Capitals", "DC", "Delhi", "Arun Jaitley Stadium"),
    ("Sunrisers Hyderabad", "SRH", "Hyderabad", "Rajiv Gandhi International Stadium"),
]

# Squad rosters per team (batters/keepers/all-rounders/bowlers)
# Includes the 5 primary verification players:
#   Virat Kohli (RCB), Rohit Sharma (MI), MS Dhoni (CSK),
#   Jasprit Bumrah (MI), Rashid Khan (GT)
TEAM_ROSTERS = {
    "MI": [
        ("Rohit Sharma", "Batsman", "Right-hand bat", "Right-arm offbreak", "India"),
        ("Suryakumar Yadav", "Batsman", "Right-hand bat", "Right-arm medium", "India"),
        ("Ishan Kishan", "Wicket-Keeper", "Left-hand bat", "None", "India"),
        ("Tilak Varma", "Batsman", "Left-hand bat", "Right-arm offbreak", "India"),
        ("Hardik Pandya", "All-Rounder", "Right-hand bat", "Right-arm medium-fast", "India"),
        ("Tim David", "Batsman", "Right-hand bat", "Right-arm offbreak", "Australia"),
        ("Jasprit Bumrah", "Bowler", "Right-hand bat", "Right-arm fast", "India"),
        ("Piyush Chawla", "Bowler", "Left-hand bat", "Legbreak googly", "India"),
        ("Gerald Coetzee", "Bowler", "Right-hand bat", "Right-arm fast", "South Africa"),
    ],
    "CSK": [
        ("Ruturaj Gaikwad", "Batsman", "Right-hand bat", "Right-arm offbreak", "India"),
        ("Devon Conway", "Batsman", "Left-hand bat", "None", "New Zealand"),
        ("Ajinkya Rahane", "Batsman", "Right-hand bat", "Right-arm medium", "India"),
        ("Shivam Dube", "All-Rounder", "Left-hand bat", "Right-arm medium", "India"),
        ("MS Dhoni", "Wicket-Keeper", "Right-hand bat", "Right-arm medium", "India"),
        ("Ravindra Jadeja", "All-Rounder", "Left-hand bat", "Slow left-arm orthodox", "India"),
        ("Deepak Chahar", "Bowler", "Right-hand bat", "Right-arm medium", "India"),
        ("Matheesha Pathirana", "Bowler", "Right-hand bat", "Right-arm fast", "Sri Lanka"),
        ("Maheesh Theekshana", "Bowler", "Right-hand bat", "Right-arm offbreak", "Sri Lanka"),
    ],
    "RCB": [
        ("Virat Kohli", "Batsman", "Right-hand bat", "Right-arm medium", "India"),
        ("Faf du Plessis", "Batsman", "Right-hand bat", "Legbreak", "South Africa"),
        ("Rajat Patidar", "Batsman", "Right-hand bat", "Right-arm offbreak", "India"),
        ("Glenn Maxwell", "All-Rounder", "Right-hand bat", "Right-arm offbreak", "Australia"),
        ("Cameron Green", "All-Rounder", "Right-hand bat", "Right-arm fast-medium", "Australia"),
        ("Dinesh Karthik", "Wicket-Keeper", "Right-hand bat", "None", "India"),
        ("Mohammed Siraj", "Bowler", "Right-hand bat", "Right-arm fast", "India"),
        ("Yash Dayal", "Bowler", "Left-hand bat", "Left-arm fast-medium", "India"),
        ("Karn Sharma", "Bowler", "Left-hand bat", "Legbreak googly", "India"),
    ],
    "KKR": [
        ("Phil Salt", "Wicket-Keeper", "Right-hand bat", "None", "England"),
        ("Sunil Narine", "All-Rounder", "Left-hand bat", "Right-arm offbreak", "West Indies"),
        ("Shreyas Iyer", "Batsman", "Right-hand bat", "Legbreak googly", "India"),
        ("Venkatesh Iyer", "All-Rounder", "Left-hand bat", "Right-arm medium", "India"),
        ("Nitish Rana", "Batsman", "Left-hand bat", "Right-arm offbreak", "India"),
        ("Rinku Singh", "Batsman", "Left-hand bat", "Right-arm offbreak", "India"),
        ("Andre Russell", "All-Rounder", "Right-hand bat", "Right-arm fast", "West Indies"),
        ("Mitchell Starc", "Bowler", "Left-hand bat", "Left-arm fast", "Australia"),
        ("Varun Chakaravarthy", "Bowler", "Right-hand bat", "Legbreak googly", "India"),
    ],
    "GT": [
        ("Shubman Gill", "Batsman", "Right-hand bat", "Right-arm offbreak", "India"),
        ("Sai Sudharsan", "Batsman", "Left-hand bat", "Legbreak", "India"),
        ("Wriddhiman Saha", "Wicket-Keeper", "Right-hand bat", "None", "India"),
        ("David Miller", "Batsman", "Left-hand bat", "Right-arm offbreak", "South Africa"),
        ("Rahul Tewatia", "All-Rounder", "Left-hand bat", "Legbreak", "India"),
        ("Vijay Shankar", "All-Rounder", "Right-hand bat", "Right-arm medium", "India"),
        ("Rashid Khan", "Bowler", "Right-hand bat", "Legbreak googly", "Afghanistan"),
        ("Mohammed Shami", "Bowler", "Right-hand bat", "Right-arm fast", "India"),
        ("Mohit Sharma", "Bowler", "Right-hand bat", "Right-arm medium", "India"),
    ],
    "RR": [
        ("Yashasvi Jaiswal", "Batsman", "Left-hand bat", "Legbreak", "India"),
        ("Jos Buttler", "Wicket-Keeper", "Right-hand bat", "None", "England"),
        ("Sanju Samson", "Wicket-Keeper", "Right-hand bat", "None", "India"),
        ("Riyan Parag", "All-Rounder", "Right-hand bat", "Legbreak", "India"),
        ("Shimron Hetmyer", "Batsman", "Left-hand bat", "None", "West Indies"),
        ("Dhruv Jurel", "Wicket-Keeper", "Right-hand bat", "None", "India"),
        ("Ravichandran Ashwin", "All-Rounder", "Right-hand bat", "Right-arm offbreak", "India"),
        ("Yuzvendra Chahal", "Bowler", "Right-hand bat", "Legbreak googly", "India"),
        ("Trent Boult", "Bowler", "Right-hand bat", "Left-arm fast-medium", "New Zealand"),
    ],
    "DC": [
        ("David Warner", "Batsman", "Left-hand bat", "Legbreak", "Australia"),
        ("Prithvi Shaw", "Batsman", "Right-hand bat", "Right-arm offbreak", "India"),
        ("Rishabh Pant", "Wicket-Keeper", "Left-hand bat", "None", "India"),
        ("Tristan Stubbs", "Batsman", "Right-hand bat", "Right-arm offbreak", "South Africa"),
        ("Axar Patel", "All-Rounder", "Left-hand bat", "Slow left-arm orthodox", "India"),
        ("Mitchell Marsh", "All-Rounder", "Right-hand bat", "Right-arm medium", "Australia"),
        ("Kuldeep Yadav", "Bowler", "Left-hand bat", "Left-arm wrist-spin", "India"),
        ("Khaleel Ahmed", "Bowler", "Right-hand bat", "Left-arm fast-medium", "India"),
        ("Anrich Nortje", "Bowler", "Right-hand bat", "Right-arm fast", "South Africa"),
    ],
    "SRH": [
        ("Travis Head", "Batsman", "Left-hand bat", "Right-arm offbreak", "Australia"),
        ("Abhishek Sharma", "All-Rounder", "Left-hand bat", "Slow left-arm orthodox", "India"),
        ("Aiden Markram", "Batsman", "Right-hand bat", "Right-arm offbreak", "South Africa"),
        ("Heinrich Klaasen", "Wicket-Keeper", "Right-hand bat", "None", "South Africa"),
        ("Nitish Kumar Reddy", "All-Rounder", "Right-hand bat", "Right-arm medium", "India"),
        ("Abdul Samad", "Batsman", "Right-hand bat", "Legbreak", "India"),
        ("Pat Cummins", "Bowler", "Right-hand bat", "Right-arm fast", "Australia"),
        ("Bhuvneshwar Kumar", "Bowler", "Right-hand bat", "Right-arm medium", "India"),
        ("T Natarajan", "Bowler", "Left-hand bat", "Left-arm medium", "India"),
    ],
}

SEASON_CHAMPIONS = {
    2020: "Mumbai Indians",
    2021: "Chennai Super Kings",
    2022: "Gujarat Titans",
    2023: "Chennai Super Kings",
    2024: "Kolkata Knight Riders",
}

# Player skill profiles to create realistic, distinct statistical signatures
ELITE_BATTERS = {"Virat Kohli", "Shubman Gill", "Ruturaj Gaikwad", "Jos Buttler", "Suryakumar Yadav", "KL Rahul", "Rohit Sharma"}
FINISHER_NOT_OUT_BIAS = {"MS Dhoni", "Ravindra Jadeja", "Andre Russell", "Rinku Singh", "Rahul Tewatia", "David Miller"}
ELITE_BOWLERS = {"Jasprit Bumrah", "Rashid Khan", "Yuzvendra Chahal", "Kuldeep Yadav", "Sunil Narine", "Trent Boult", "Mohammed Shami"}


def generate_dataset(seed: int = 42) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Generate clean base IPL matches/deliveries and inject controlled dirty data."""
    rng = np.random.default_rng(seed)

    # Build players metadata table
    player_rows = []
    for code, roster in TEAM_ROSTERS.items():
        for name, role, bat_style, bowl_style, nat in roster:
            player_rows.append({
                "player_name": name,
                "team_code": code,
                "primary_role": role,
                "batting_style": bat_style,
                "bowling_style": bowl_style,
                "nationality": nat,
            })
    players_df = pd.DataFrame(player_rows)

    team_lookup = {code: (name, city, venue) for name, code, city, venue in TEAMS}
    team_codes = [t[1] for t in TEAMS]

    matches = []
    deliveries = []
    match_id = 1001
    delivery_id = 1

    for season in [2020, 2021, 2022, 2023, 2024]:
        # 14 league/playoff matches per season (70 matches total)
        pairings = []
        for i in range(len(team_codes)):
            for j in range(i + 1, len(team_codes)):
                pairings.append((team_codes[i], team_codes[j]))
        rng.shuffle(pairings)
        season_pairs = pairings[:14]

        for idx, (t1_code, t2_code) in enumerate(season_pairs):
            t1_name, city, venue = team_lookup[t1_code]
            t2_name, _, _ = team_lookup[t2_code]

            month = 4 if idx < 9 else 5
            day = ((idx * 3) % 27) + 1
            match_date = f"{season}-{month:02d}-{day:02d}"

            toss_winner_code = t1_code if rng.random() < 0.5 else t2_code
            toss_decision = "field" if rng.random() < 0.65 else "bat"

            if toss_decision == "bat":
                first_bat, first_bowl = toss_winner_code, (t2_code if toss_winner_code == t1_code else t1_code)
            else:
                first_bowl, first_bat = toss_winner_code, (t2_code if toss_winner_code == t1_code else t1_code)

            inning_totals = {}
            inning_wickets = {}

            for inning_num, (bat_code, bowl_code) in enumerate([(first_bat, first_bowl), (first_bowl, first_bat)], start=1):
                bat_roster = [p[0] for p in TEAM_ROSTERS[bat_code]]
                bowlers_pool = [
                    p[0] for p in TEAM_ROSTERS[bowl_code]
                    if p[1] in ("Bowler", "All-Rounder")
                ][-5:]

                striker_idx = 0
                non_striker_idx = 1
                next_batter_idx = 2
                wickets_fallen = 0
                total_inning_runs = 0
                target = inning_totals.get(1, 999) + 1

                for over in range(1, 21):
                    if wickets_fallen >= 8 or (inning_num == 2 and total_inning_runs >= target):
                        break
                    bowler = bowlers_pool[(over - 1) % len(bowlers_pool)]
                    legal_balls_in_over = 0
                    ball_seq = 1

                    while legal_balls_in_over < 6:
                        if wickets_fallen >= 8 or (inning_num == 2 and total_inning_runs >= target):
                            break

                        striker = bat_roster[striker_idx]
                        non_striker = bat_roster[non_striker_idx]

                        # Determine extra
                        extra_roll = rng.random()
                        if extra_roll < 0.032:
                            extra_type = "wides"
                            extra_runs = 1
                            batsman_runs = 0
                            is_legal = 0
                            is_batter_ball = 0
                        elif extra_roll < 0.042:
                            extra_type = "noballs"
                            extra_runs = 1
                            batsman_runs = int(rng.choice([0, 1, 4, 6], p=[0.4, 0.35, 0.15, 0.10]))
                            is_legal = 0
                            is_batter_ball = 1
                        elif extra_roll < 0.052:
                            extra_type = "legbyes"
                            extra_runs = 1
                            batsman_runs = 0
                            is_legal = 1
                            is_batter_ball = 1
                        else:
                            extra_type = "none"
                            extra_runs = 0
                            is_legal = 1
                            is_batter_ball = 1
                            # Scoring distribution tailored by player tier
                            if striker in ELITE_BATTERS:
                                probs = [0.28, 0.40, 0.09, 0.01, 0.14, 0.08]
                            elif striker in FINISHER_NOT_OUT_BIAS:
                                probs = [0.26, 0.36, 0.10, 0.01, 0.13, 0.14]
                            elif striker_idx >= 6:  # tailenders
                                probs = [0.46, 0.34, 0.06, 0.01, 0.09, 0.04]
                            else:
                                probs = [0.34, 0.39, 0.08, 0.01, 0.12, 0.06]
                            batsman_runs = int(rng.choice([0, 1, 2, 3, 4, 6], p=probs))

                        # Wicket logic (only on non-wide balls; lower dismissal probability for finisher/elite)
                        is_wicket = 0
                        is_bowler_wicket = 0
                        player_dismissed = ""
                        dismissal_kind = "none"

                        if extra_type != "wides" and batsman_runs == 0 and extra_type != "noballs":
                            wicket_prob = 0.145
                            if bowler in ELITE_BOWLERS:
                                wicket_prob += 0.045
                            if striker in FINISHER_NOT_OUT_BIAS:
                                wicket_prob *= 0.50
                            elif striker in ELITE_BATTERS:
                                wicket_prob *= 0.72
                            if over >= 16:
                                wicket_prob += 0.040

                            if rng.random() < wicket_prob:
                                is_wicket = 1
                                player_dismissed = striker
                                dismissal_kind = str(rng.choice(
                                    ["caught", "bowled", "lbw", "run out", "stumped"],
                                    p=[0.56, 0.20, 0.11, 0.08, 0.05]
                                ))
                                is_bowler_wicket = 0 if dismissal_kind == "run out" else 1

                        total_runs = batsman_runs + extra_runs
                        total_inning_runs += total_runs

                        deliveries.append({
                            "delivery_id": delivery_id,
                            "match_id": match_id,
                            "season": season,
                            "inning": inning_num,
                            "batting_team": team_lookup[bat_code][0],
                            "bowling_team": team_lookup[bowl_code][0],
                            "over": over,
                            "ball": ball_seq,
                            "batter": striker,
                            "bowler": bowler,
                            "non_striker": non_striker,
                            "batsman_runs": batsman_runs,
                            "extra_runs": extra_runs,
                            "total_runs": total_runs,
                            "extra_type": extra_type,
                            "is_wicket": is_wicket,
                            "player_dismissed": player_dismissed,
                            "dismissal_kind": dismissal_kind,
                        })
                        delivery_id += 1
                        ball_seq += 1
                        if is_legal:
                            legal_balls_in_over += 1

                        if is_wicket:
                            wickets_fallen += 1
                            if next_batter_idx < len(bat_roster):
                                striker_idx = next_batter_idx
                                next_batter_idx += 1
                            else:
                                break
                        elif batsman_runs in (1, 3):
                            striker_idx, non_striker_idx = non_striker_idx, striker_idx

                    # End of over strike swap
                    striker_idx, non_striker_idx = non_striker_idx, striker_idx

                inning_totals[inning_num] = total_inning_runs
                inning_wickets[inning_num] = wickets_fallen

            t1_score = inning_totals.get(1, 0)
            t2_score = inning_totals.get(2, 0)
            if t1_score > t2_score:
                winner_name = team_lookup[first_bat][0]
                result_type = "runs"
                win_margin = t1_score - t2_score
            elif t2_score > t1_score:
                winner_name = team_lookup[first_bowl][0]
                result_type = "wickets"
                win_margin = max(1, 10 - inning_wickets.get(2, 0))
            else:
                winner_name = team_lookup[first_bat][0]
                result_type = "tie"
                win_margin = 0

            matches.append({
                "match_id": match_id,
                "season": season,
                "match_date": match_date,
                "city": city,
                "venue": venue,
                "team1": t1_name,
                "team2": t2_name,
                "toss_winner": team_lookup[toss_winner_code][0],
                "toss_decision": toss_decision,
                "winner": winner_name,
                "result_type": result_type,
                "win_margin": win_margin,
            })
            match_id += 1

    matches_df = pd.DataFrame(matches)
    deliveries_df = pd.DataFrame(deliveries)

    # ------------------------------------------------------------------------
    # Inject Realistic Data-Quality Issues into Raw Data (Fixed Seed)
    # ------------------------------------------------------------------------
    dirty_matches = matches_df.copy()
    dirty_deliveries = deliveries_df.copy()

    # 1. Legacy/inconsistent team name variants (e.g., Bangalore vs Bengaluru)
    rcb_idx = dirty_matches.index[dirty_matches["team1"] == "Royal Challengers Bengaluru"][:5]
    dirty_matches.loc[rcb_idx, "team1"] = "Royal Challengers Bangalore"
    dc_idx = dirty_matches.index[dirty_matches["team2"] == "Delhi Capitals"][:4]
    dirty_matches.loc[dc_idx, "team2"] = "Delhi Daredevils"

    del_rcb_idx = dirty_deliveries.index[dirty_deliveries["batting_team"] == "Royal Challengers Bengaluru"][:40]
    dirty_deliveries.loc[del_rcb_idx, "batting_team"] = "Royal Challengers Bangalore"
    del_dc_idx = dirty_deliveries.index[dirty_deliveries["bowling_team"] == "Delhi Capitals"][:35]
    dirty_deliveries.loc[del_dc_idx, "bowling_team"] = "Delhi Daredevils"

    # 2. Mixed date formats in matches (DD-MM-YYYY and YYYY/MM/DD)
    dirty_matches.loc[dirty_matches.index[:6], "match_date"] = (
        pd.to_datetime(dirty_matches.loc[dirty_matches.index[:6], "match_date"]).dt.strftime("%d-%m-%Y")
    )
    dirty_matches.loc[dirty_matches.index[6:11], "match_date"] = (
        pd.to_datetime(dirty_matches.loc[dirty_matches.index[6:11], "match_date"]).dt.strftime("%Y/%m/%d")
    )

    # 3. Missing city values (5 matches)
    dirty_matches.loc[dirty_matches.index[12:17], "city"] = np.nan

    # 4. Player name whitespace & casing inconsistencies (28 delivery rows)
    vk_rows = dirty_deliveries.index[dirty_deliveries["batter"] == "Virat Kohli"][:15]
    dirty_deliveries.loc[vk_rows, "batter"] = "  virat kohli "
    jb_rows = dirty_deliveries.index[dirty_deliveries["bowler"] == "Jasprit Bumrah"][:13]
    dirty_deliveries.loc[jb_rows, "bowler"] = "jasprit bumrah  "

    # 5. Missing `ball` numbers (25 delivery rows - Key Test Case!)
    missing_ball_idx = rng.choice(dirty_deliveries.index, size=25, replace=False)
    dirty_deliveries.loc[missing_ball_idx, "ball"] = np.nan

    # 6. Missing `extra_type` & `dismissal_kind` (set to NaN where 'none')
    none_extra_idx = dirty_deliveries.index[dirty_deliveries["extra_type"] == "none"][:50]
    dirty_deliveries.loc[none_extra_idx, "extra_type"] = np.nan
    none_dis_idx = dirty_deliveries.index[dirty_deliveries["dismissal_kind"] == "none"][:50]
    dirty_deliveries.loc[none_dis_idx, "dismissal_kind"] = np.nan

    # 7. Invalid negative runs & >6 runs (14 delivery rows)
    neg_idx = rng.choice(dirty_deliveries.index, size=9, replace=False)
    dirty_deliveries.loc[neg_idx, "batsman_runs"] = -1
    dirty_deliveries.loc[neg_idx, "total_runs"] = -1
    high_idx = rng.choice(dirty_deliveries.index, size=5, replace=False)
    dirty_deliveries.loc[high_idx, "batsman_runs"] = 8
    dirty_deliveries.loc[high_idx, "total_runs"] = 8

    # 8. Out-of-range over numbers (0 and 25 in 10 rows)
    bad_over_idx = rng.choice(dirty_deliveries.index, size=10, replace=False)
    dirty_deliveries.loc[bad_over_idx[:5], "over"] = 0
    dirty_deliveries.loc[bad_over_idx[5:], "over"] = 25

    # 9. Duplicate rows (2 duplicate matches, 30 duplicate deliveries)
    dirty_matches = pd.concat([dirty_matches, dirty_matches.iloc[:2]], ignore_index=True)
    dirty_deliveries = pd.concat([dirty_deliveries, dirty_deliveries.iloc[:30]], ignore_index=True)

    return dirty_matches, dirty_deliveries, players_df


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate raw Kaggle-compatible IPL CSV datasets.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    matches_df, deliveries_df, players_df = generate_dataset(seed=args.seed)

    matches_path = RAW_DIR / "matches.csv"
    deliveries_path = RAW_DIR / "deliveries.csv"
    players_path = RAW_DIR / "players_metadata.csv"

    matches_df.to_csv(matches_path, index=False)
    deliveries_df.to_csv(deliveries_path, index=False)
    players_df.to_csv(players_path, index=False)

    print(f"[OK] Generated {len(matches_df)} raw match rows -> {matches_path}")
    print(f"[OK] Generated {len(deliveries_df)} raw delivery rows -> {deliveries_path}")
    print(f"[OK] Generated {len(players_df)} player metadata rows -> {players_path}")


if __name__ == "__main__":
    main()
