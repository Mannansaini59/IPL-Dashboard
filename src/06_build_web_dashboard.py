"""
06_build_web_dashboard.py
-------------------------
Generates a standalone, interactive static web dashboard (`site/index.html`)
for GitHub Pages deployment using real aggregated data from `data/clean/`
and `reports/`. Includes interactive Season/Team/Role filters, KPI cards,
Player Spotlight Cards, Season Leaders, Head-to-Head Player Comparison,
and Data Quality & SQL Verification tables.
"""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = ROOT_DIR / "data" / "clean"
REPORTS_DIR = ROOT_DIR / "reports"
SITE_DIR = ROOT_DIR / "site"


def build_web_data() -> dict:
    """Aggregate clean star-schema tables into compact JSON for client-side filtering."""
    dim_season = pd.read_csv(CLEAN_DIR / "dim_season.csv")
    dim_team = pd.read_csv(CLEAN_DIR / "dim_team.csv")
    dim_player = pd.read_csv(CLEAN_DIR / "dim_player.csv", keep_default_na=False)
    dim_match = pd.read_csv(CLEAN_DIR / "dim_match.csv")
    fact = pd.read_csv(CLEAN_DIR / "fact_deliveries.csv")
    dq_log = pd.read_csv(REPORTS_DIR / "data_quality_log.csv")
    q3 = pd.read_csv(REPORTS_DIR / "sql_outputs" / "query_3.csv")
    tests = pd.read_csv(REPORTS_DIR / "test_results.csv")

    match_season = dim_match[["match_id", "season_id"]].merge(dim_season, on="season_id")
    fact_s = fact.merge(match_season, on="match_id", how="left")
    team_map = dict(zip(dim_team["team_id"], dim_team["team_name"]))
    fact_s["batting_team"] = fact_s["batting_team_id"].map(team_map)
    fact_s["bowling_team"] = fact_s["bowling_team_id"].map(team_map)
    fact_s["inning_key"] = fact_s["match_id"].astype(str) + "-" + fact_s["inning"].astype(str)

    # Pre-aggregate per (player_id, season_year, team) for instant browser filtering
    bat_agg = (
        fact_s.groupby(["batter_id", "season_year", "batting_team"], as_index=False)
        .agg(
            innings=("inning_key", "nunique"),
            runs=("batsman_runs", "sum"),
            balls=("is_batter_ball", "sum"),
            fours=("batsman_runs", lambda s: int((s == 4).sum())),
            sixes=("batsman_runs", lambda s: int((s == 6).sum())),
        )
    )
    outs_agg = (
        fact_s[(fact_s["is_wicket"] == 1) & (fact_s["player_dismissed_id"].notna())]
        .groupby(["player_dismissed_id", "season_year", "batting_team"], as_index=False)
        .agg(dismissals=("is_wicket", "sum"))
        .rename(columns={"player_dismissed_id": "batter_id"})
    )
    bat_full = bat_agg.merge(outs_agg, on=["batter_id", "season_year", "batting_team"], how="left")
    bat_full["dismissals"] = bat_full["dismissals"].fillna(0).astype(int)

    fact_s["bowler_runs"] = fact_s["total_runs"].where(~fact_s["extra_type"].isin(["byes", "legbyes", "penalty"]), 0)
    bowl_full = (
        fact_s.groupby(["bowler_id", "season_year", "bowling_team"], as_index=False)
        .agg(
            legal_balls=("is_legal_ball", "sum"),
            runs_conceded=("bowler_runs", "sum"),
            wickets=("is_bowler_wicket", "sum"),
        )
    )

    fact_s["phase"] = pd.cut(fact_s["over_num"], bins=[0, 6, 15, 20], labels=["Powerplay (1-6)", "Middle (7-15)", "Death (16-20)"])
    phase_agg = (
        fact_s.groupby(["season_year", "phase"], observed=False, as_index=False)
        .agg(runs=("total_runs", "sum"), legal_balls=("is_legal_ball", "sum"), wickets=("is_wicket", "sum"))
    )
    phase_agg["phase"] = phase_agg["phase"].astype(str)

    return {
        "seasons": sorted(dim_season["season_year"].astype(int).tolist()),
        "teams": sorted(dim_team["team_name"].tolist()),
        "players": dim_player.to_dict(orient="records"),
        "batting": bat_full.to_dict(orient="records"),
        "bowling": bowl_full.to_dict(orient="records"),
        "phases": phase_agg.to_dict(orient="records"),
        "summary": {
            "matches": int(len(dim_match)),
            "deliveries": int(len(fact)),
            "runs": int(fact["total_runs"].sum()),
            "sixes": int((fact["batsman_runs"] == 6).sum()),
            "run_rate": round(float(fact["total_runs"].sum() * 6.0 / fact["is_legal_ball"].sum()), 2),
        },
        "sample_5": q3.to_dict(orient="records"),
        "dq_log": dq_log.to_dict(orient="records"),
        "tests": tests.to_dict(orient="records"),
    }


def build_html() -> Path:
    SITE_DIR.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(build_web_data())

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>IPL Player Performance Dashboard | Project 21</title>
  <script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
  <style>
    :root {{
      --bg: #0b132b;
      --panel: #152238;
      --card: #1c2e4a;
      --accent: #ffd166;
      --blue: #38bdf8;
      --text: #f8fafc;
      --muted: #94a3b8;
      --border: #2a4365;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }}
    header {{
      background: linear-gradient(135deg, #0f2942 0%, #1d4ed8 100%);
      padding: 22px 28px;
      border-bottom: 2px solid var(--accent);
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
    }}
    header h1 {{ margin: 0; font-size: 1.65rem; }}
    header p {{ margin: 4px 0 0; color: #dbeafe; font-size: 0.92rem; }}
    .repo-btn {{
      background: var(--accent);
      color: #0b132b;
      padding: 9px 16px;
      border-radius: 8px;
      font-weight: 700;
      text-decoration: none;
      font-size: 0.9rem;
    }}
    .container {{ max-width: 1320px; margin: 0 auto; padding: 20px; }}
    .filters {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 16px;
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
      gap: 14px;
      margin-bottom: 20px;
    }}
    label {{ display: block; font-size: 0.82rem; color: var(--muted); margin-bottom: 5px; font-weight: 600; }}
    select {{
      width: 100%;
      padding: 9px 10px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--card);
      color: var(--text);
      font-size: 0.92rem;
    }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 14px;
      margin-bottom: 22px;
    }}
    .kpi {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 16px;
    }}
    .kpi .label {{ font-size: 0.82rem; color: var(--muted); }}
    .kpi .value {{ font-size: 1.75rem; font-weight: 800; color: var(--accent); margin-top: 4px; }}
    .tabs {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 18px; }}
    .tab-btn {{
      background: var(--panel);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 10px 18px;
      border-radius: 8px;
      cursor: pointer;
      font-weight: 600;
    }}
    .tab-btn.active {{ background: var(--accent); color: #0b132b; border-color: var(--accent); }}
    .tab-panel {{ display: none; }}
    .tab-panel.active {{ display: block; }}
    .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); gap: 18px; margin-bottom: 18px; }}
    .panel {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 18px;
      margin-bottom: 18px;
    }}
    .player-card {{
      background: linear-gradient(135deg, #0f2942 0%, #1b3b5f 100%);
      border: 1px solid #3b82f6;
      border-radius: 12px;
      padding: 18px;
      margin-top: 12px;
    }}
    .player-card h3 {{ margin: 0 0 6px; color: var(--accent); }}
    .pill {{
      display: inline-block;
      background: rgba(255,255,255,0.1);
      padding: 6px 11px;
      border-radius: 8px;
      margin: 5px 6px 0 0;
      font-size: 0.86rem;
    }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.88rem; margin-top: 10px; }}
    th, td {{ padding: 9px 10px; border-bottom: 1px solid var(--border); text-align: left; }}
    th {{ color: var(--accent); background: rgba(255,255,255,0.04); }}
    footer {{ text-align: center; color: var(--muted); font-size: 0.84rem; padding: 24px 10px; }}
    @media (max-width: 600px) {{ .grid-2 {{ grid-template-columns: 1fr; }} }}
  </style>
</head>
<body>
  <header>
    <div>
      <h1>🏏 IPL Player Performance Dashboard</h1>
      <p>Project No. 21 (HCL Tech Data Analytics Program) &bull; Star-Schema Python &amp; SQL Analytics</p>
    </div>
    <a class="repo-btn" href="https://github.com/Mannansaini59/ipl-player-performance-dashboard" target="_blank" rel="noopener">View GitHub Repo &rarr;</a>
  </header>

  <div class="container">
    <div class="filters">
      <div>
        <label for="seasonFilter">IPL Season</label>
        <select id="seasonFilter"><option value="ALL">All Seasons (2020–2024)</option></select>
      </div>
      <div>
        <label for="teamFilter">Franchise</label>
        <select id="teamFilter"><option value="ALL">All Franchises</option></select>
      </div>
      <div>
        <label for="roleFilter">Player Role</label>
        <select id="roleFilter">
          <option value="ALL">All Roles</option>
          <option value="Batsman">Batsman</option>
          <option value="Bowler">Bowler</option>
          <option value="All-Rounder">All-Rounder</option>
          <option value="Wicket-Keeper">Wicket-Keeper</option>
        </select>
      </div>
    </div>

    <div class="kpi-grid">
      <div class="kpi"><div class="label">Matches Analyzed</div><div class="value" id="kpiMatches">-</div></div>
      <div class="kpi"><div class="label">Cleaned Deliveries</div><div class="value" id="kpiDeliveries">-</div></div>
      <div class="kpi"><div class="label">Filtered Batting Runs</div><div class="value" id="kpiRuns">-</div></div>
      <div class="kpi"><div class="label">Filtered Sixes</div><div class="value" id="kpiSixes">-</div></div>
      <div class="kpi"><div class="label">Overall Run Rate</div><div class="value" id="kpiRR">-</div></div>
    </div>

    <div class="tabs">
      <button class="tab-btn active" onclick="openTab('tabOverview', this)">📊 Overview &amp; Leaders</button>
      <button class="tab-btn" onclick="openTab('tabCards', this)">🃏 Player Cards</button>
      <button class="tab-btn" onclick="openTab('tabCompare', this)">⚔️ Player Comparison</button>
      <button class="tab-btn" onclick="openTab('tabQuality', this)">🛡️ Quality &amp; SQL Verification</button>
    </div>

    <div id="tabOverview" class="tab-panel active">
      <div class="grid-2">
        <div class="panel"><div id="chartTopBat"></div></div>
        <div class="panel"><div id="chartTopBowl"></div></div>
      </div>
      <div class="panel"><div id="chartPhase"></div></div>
    </div>

    <div id="tabCards" class="tab-panel">
      <div class="panel">
        <label for="playerSelect">Select Player for Performance Card</label>
        <select id="playerSelect"></select>
        <div id="playerSpotlight"></div>
      </div>
      <div class="panel">
        <h3>Season Run Progression</h3>
        <div id="chartPlayerSeason"></div>
      </div>
    </div>

    <div id="tabCompare" class="tab-panel">
      <div class="grid-2">
        <div class="panel">
          <label for="cmpA">Select Player A</label>
          <select id="cmpA"></select>
          <div id="cardA"></div>
        </div>
        <div class="panel">
          <label for="cmpB">Select Player B</label>
          <select id="cmpB"></select>
          <div id="cardB"></div>
        </div>
      </div>
      <div class="panel"><div id="chartCompare"></div></div>
    </div>

    <div id="tabQuality" class="tab-panel">
      <div class="panel">
        <h3>5 Sample Players Reconciliation (Python == SQLite Star Schema)</h3>
        <div id="tableSample5"></div>
      </div>
      <div class="panel">
        <h3>Data Cleaning &amp; Quality Audit Log</h3>
        <div id="tableDQ"></div>
      </div>
      <div class="panel">
        <h3>Automated Test Suite Results</h3>
        <div id="tableTests"></div>
      </div>
    </div>
  </div>

  <footer>
    IPL Player Performance Dashboard &bull; Reconciled across Python (pandas), SQLite Star Schema &amp; Oracle SQL Views &bull; Deployed on GitHub Pages
  </footer>

  <script>
    const DATA = {payload};
    const playerById = Object.fromEntries(DATA.players.map(p => [p.player_id, p]));

    function openTab(id, btn) {{
      document.querySelectorAll('.tab-panel').forEach(el => el.classList.remove('active'));
      document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
      document.getElementById(id).classList.add('active');
      btn.classList.add('active');
      window.dispatchEvent(new Event('resize'));
    }}

    function initSelectors() {{
      const sEl = document.getElementById('seasonFilter');
      DATA.seasons.forEach(s => sEl.add(new Option(s, s)));
      const tEl = document.getElementById('teamFilter');
      DATA.teams.forEach(t => tEl.add(new Option(t, t)));

      const sortedPlayers = [...DATA.players].sort((a, b) => a.player_name.localeCompare(b.player_name));
      ['playerSelect', 'cmpA', 'cmpB'].forEach(id => {{
        const sel = document.getElementById(id);
        sortedPlayers.forEach(p => sel.add(new Option(p.player_name, p.player_id)));
      }});
      const vk = sortedPlayers.find(p => p.player_name === 'Virat Kohli');
      const rs = sortedPlayers.find(p => p.player_name === 'Rohit Sharma');
      if (vk) {{ document.getElementById('playerSelect').value = vk.player_id; document.getElementById('cmpA').value = vk.player_id; }}
      if (rs) {{ document.getElementById('cmpB').value = rs.player_id; }}

      ['seasonFilter', 'teamFilter', 'roleFilter'].forEach(id => document.getElementById(id).addEventListener('change', renderAll));
      document.getElementById('playerSelect').addEventListener('change', renderPlayerSpotlight);
      document.getElementById('cmpA').addEventListener('change', renderComparison);
      document.getElementById('cmpB').addEventListener('change', renderComparison);
    }}

    function getFilteredStats() {{
      const season = document.getElementById('seasonFilter').value;
      const team = document.getElementById('teamFilter').value;
      const role = document.getElementById('roleFilter').value;

      const batMap = {{}};
      let totalRuns = 0, totalSixes = 0;
      DATA.batting.forEach(r => {{
        const p = playerById[r.batter_id];
        if (!p) return;
        if (season !== 'ALL' && String(r.season_year) !== season) return;
        if (team !== 'ALL' && r.batting_team !== team) return;
        if (role !== 'ALL' && p.primary_role !== role) return;
        totalRuns += r.runs;
        totalSixes += r.sixes;
        if (!batMap[p.player_id]) batMap[p.player_id] = {{ player: p, innings: 0, runs: 0, balls: 0, fours: 0, sixes: 0, dismissals: 0 }};
        const b = batMap[p.player_id];
        b.innings += r.innings; b.runs += r.runs; b.balls += r.balls; b.fours += r.fours; b.sixes += r.sixes; b.dismissals += r.dismissals;
      }});

      const bowlMap = {{}};
      DATA.bowling.forEach(r => {{
        const p = playerById[r.bowler_id];
        if (!p) return;
        if (season !== 'ALL' && String(r.season_year) !== season) return;
        if (team !== 'ALL' && r.bowling_team !== team) return;
        if (role !== 'ALL' && p.primary_role !== role) return;
        if (!bowlMap[p.player_id]) bowlMap[p.player_id] = {{ player: p, legal_balls: 0, runs_conceded: 0, wickets: 0 }};
        const w = bowlMap[p.player_id];
        w.legal_balls += r.legal_balls; w.runs_conceded += r.runs_conceded; w.wickets += r.wickets;
      }});

      const batters = Object.values(batMap).map(b => ({{
        ...b,
        not_outs: b.innings - b.dismissals,
        avg: b.dismissals > 0 ? +(b.runs / b.dismissals).toFixed(2) : b.runs,
        sr: b.balls > 0 ? +((b.runs * 100) / b.balls).toFixed(2) : 0
      }})).sort((a, b) => b.runs - a.runs);

      const bowlers = Object.values(bowlMap).map(w => ({{
        ...w,
        overs: +(w.legal_balls / 6).toFixed(1),
        econ: w.legal_balls > 0 ? +(w.runs_conceded / (w.legal_balls / 6)).toFixed(2) : 0
      }})).sort((a, b) => b.wickets - a.wickets || a.econ - b.econ);

      return {{ batters, bowlers, totalRuns, totalSixes }};
    }}

    function cardHTML(pid, batMap, bowlMap) {{
      const p = playerById[pid];
      const b = batMap[pid] || {{ innings: 0, not_outs: 0, runs: 0, avg: 0, sr: 0, fours: 0, sixes: 0 }};
      const w = bowlMap[pid] || {{ wickets: 0, overs: 0, econ: 0 }};
      return `
        <div class="player-card">
          <h3>🏏 ${{p.player_name}}</h3>
          <div style="color:#cbd5e1;font-size:0.88rem;margin-bottom:8px;">
            <b>Role:</b> ${{p.primary_role}} &bull; <b>Nationality:</b> ${{p.nationality}} &bull; <b>Bat:</b> ${{p.batting_style}} &bull; <b>Bowl:</b> ${{p.bowling_style}}
          </div>
          <div>
            <span class="pill"><b>Runs:</b> ${{b.runs}}</span>
            <span class="pill"><b>Innings (NO):</b> ${{b.innings}} (${{b.not_outs}})</span>
            <span class="pill"><b>Bat Avg:</b> ${{b.avg}}</span>
            <span class="pill"><b>Strike Rate:</b> ${{b.sr}}</span>
            <span class="pill"><b>4s / 6s:</b> ${{b.fours}} / ${{b.sixes}}</span>
            <span class="pill"><b>Wickets:</b> ${{w.wickets}}</span>
            <span class="pill"><b>Overs:</b> ${{w.overs}}</span>
            <span class="pill"><b>Economy:</b> ${{w.econ}}</span>
          </div>
        </div>`;
    }}

    const layoutBase = {{
      paper_bgcolor: 'rgba(0,0,0,0)',
      plot_bgcolor: 'rgba(0,0,0,0)',
      font: {{ color: '#f8fafc' }},
      margin: {{ t: 44, r: 20, b: 44, l: 130 }}
    }};

    function renderAll() {{
      const {{ batters, bowlers, totalRuns, totalSixes }} = getFilteredStats();
      document.getElementById('kpiMatches').textContent = DATA.summary.matches;
      document.getElementById('kpiDeliveries').textContent = DATA.summary.deliveries.toLocaleString();
      document.getElementById('kpiRuns').textContent = totalRuns.toLocaleString();
      document.getElementById('kpiSixes').textContent = totalSixes.toLocaleString();
      document.getElementById('kpiRR').textContent = DATA.summary.run_rate;

      const top10Bat = batters.slice(0, 10).reverse();
      Plotly.newPlot('chartTopBat', [{{
        type: 'bar', orientation: 'h',
        x: top10Bat.map(b => b.runs),
        y: top10Bat.map(b => b.player.player_name),
        text: top10Bat.map(b => `${{b.runs}} (SR ${{b.sr}})`),
        textposition: 'auto',
        marker: {{ color: '#38bdf8' }}
      }}], {{ ...layoutBase, title: 'Top 10 Run Scorers (Filtered)' }}, {{ responsive: true }});

      const top10Bowl = bowlers.slice(0, 10).reverse();
      Plotly.newPlot('chartTopBowl', [{{
        type: 'bar', orientation: 'h',
        x: top10Bowl.map(w => w.wickets),
        y: top10Bowl.map(w => w.player.player_name),
        text: top10Bowl.map(w => `${{w.wickets}} wkts (Econ ${{w.econ}})`),
        textposition: 'auto',
        marker: {{ color: '#a78bfa' }}
      }}], {{ ...layoutBase, title: 'Top 10 Wicket Takers (Filtered)' }}, {{ responsive: true }});

      const season = document.getElementById('seasonFilter').value;
      const phaseOrder = ['Powerplay (1-6)', 'Middle (7-15)', 'Death (16-20)'];
      const phaseTotals = Object.fromEntries(phaseOrder.map(ph => [ph, {{ runs: 0, balls: 0 }}]));
      DATA.phases.forEach(r => {{
        if (season !== 'ALL' && String(r.season_year) !== season) return;
        if (phaseTotals[r.phase]) {{ phaseTotals[r.phase].runs += r.runs; phaseTotals[r.phase].balls += r.legal_balls; }}
      }});
      const phaseRR = phaseOrder.map(ph => phaseTotals[ph].balls > 0 ? +(phaseTotals[ph].runs * 6 / phaseTotals[ph].balls).toFixed(2) : 0);
      Plotly.newPlot('chartPhase', [{{
        type: 'bar', x: phaseOrder, y: phaseRR, text: phaseRR.map(v => `${{v}} RPO`), textposition: 'auto',
        marker: {{ color: ['#38bdf8', '#f59e0b', '#ef4444'] }}
      }}], {{ ...layoutBase, margin: {{ t: 44, r: 20, b: 44, l: 60 }}, title: 'Scoring Run Rate by Match Phase' }}, {{ responsive: true }});

      renderPlayerSpotlight();
      renderComparison();
    }}

    function getCareerMaps() {{
      const batMap = {{}};
      DATA.batting.forEach(r => {{
        if (!batMap[r.batter_id]) batMap[r.batter_id] = {{ innings: 0, runs: 0, balls: 0, fours: 0, sixes: 0, dismissals: 0 }};
        const b = batMap[r.batter_id];
        b.innings += r.innings; b.runs += r.runs; b.balls += r.balls; b.fours += r.fours; b.sixes += r.sixes; b.dismissals += r.dismissals;
      }});
      Object.values(batMap).forEach(b => {{
        b.not_outs = b.innings - b.dismissals;
        b.avg = b.dismissals > 0 ? +(b.runs / b.dismissals).toFixed(2) : b.runs;
        b.sr = b.balls > 0 ? +((b.runs * 100) / b.balls).toFixed(2) : 0;
      }});
      const bowlMap = {{}};
      DATA.bowling.forEach(r => {{
        if (!bowlMap[r.bowler_id]) bowlMap[r.bowler_id] = {{ legal_balls: 0, runs_conceded: 0, wickets: 0 }};
        const w = bowlMap[r.bowler_id];
        w.legal_balls += r.legal_balls; w.runs_conceded += r.runs_conceded; w.wickets += r.wickets;
      }});
      Object.values(bowlMap).forEach(w => {{
        w.overs = +(w.legal_balls / 6).toFixed(1);
        w.econ = w.legal_balls > 0 ? +(w.runs_conceded / (w.legal_balls / 6)).toFixed(2) : 0;
      }});
      return {{ batMap, bowlMap }};
    }}

    function renderPlayerSpotlight() {{
      const pid = Number(document.getElementById('playerSelect').value);
      const {{ batMap, bowlMap }} = getCareerMaps();
      document.getElementById('playerSpotlight').innerHTML = cardHTML(pid, batMap, bowlMap);

      const sRuns = Object.fromEntries(DATA.seasons.map(s => [s, 0]));
      DATA.batting.filter(r => r.batter_id === pid).forEach(r => {{ sRuns[r.season_year] += r.runs; }});
      Plotly.newPlot('chartPlayerSeason', [{{
        type: 'scatter', mode: 'lines+markers',
        x: DATA.seasons, y: DATA.seasons.map(s => sRuns[s]),
        line: {{ color: '#ffd166', width: 3 }}, marker: {{ size: 9 }}
      }}], {{ ...layoutBase, margin: {{ t: 30, r: 20, b: 40, l: 60 }}, xaxis: {{ type: 'category' }}, yaxis: {{ title: 'Runs' }} }}, {{ responsive: true }});
    }}

    function renderComparison() {{
      const pidA = Number(document.getElementById('cmpA').value);
      const pidB = Number(document.getElementById('cmpB').value);
      const {{ batMap, bowlMap }} = getCareerMaps();
      document.getElementById('cardA').innerHTML = cardHTML(pidA, batMap, bowlMap);
      document.getElementById('cardB').innerHTML = cardHTML(pidB, batMap, bowlMap);

      const traceFor = (pid, color) => {{
        const sRuns = Object.fromEntries(DATA.seasons.map(s => [s, 0]));
        DATA.batting.filter(r => r.batter_id === pid).forEach(r => {{ sRuns[r.season_year] += r.runs; }});
        return {{
          name: playerById[pid].player_name,
          type: 'scatter', mode: 'lines+markers',
          x: DATA.seasons, y: DATA.seasons.map(s => sRuns[s]),
          line: {{ color, width: 3 }}, marker: {{ size: 8 }}
        }};
      }};
      Plotly.newPlot('chartCompare', [traceFor(pidA, '#38bdf8'), traceFor(pidB, '#ffd166')],
        {{ ...layoutBase, margin: {{ t: 44, r: 20, b: 44, l: 60 }}, title: 'Head-to-Head Season Run Comparison', xaxis: {{ type: 'category' }}, yaxis: {{ title: 'Runs' }} }},
        {{ responsive: true }}
      );
    }}

    function renderTable(containerId, rows) {{
      if (!rows.length) return;
      const cols = Object.keys(rows[0]);
      const head = cols.map(c => `<th>${{c}}</th>`).join('');
      const body = rows.map(r => `<tr>${{cols.map(c => `<td>${{r[c]}}</td>`).join('')}}</tr>`).join('');
      document.getElementById(containerId).innerHTML = `<table><thead><tr>${{head}}</tr></thead><tbody>${{body}}</tbody></table>`;
    }}

    initSelectors();
    renderAll();
    renderTable('tableSample5', DATA.sample_5);
    renderTable('tableDQ', DATA.dq_log);
    renderTable('tableTests', DATA.tests);
  </script>
</body>
</html>
"""
    out_path = SITE_DIR / "index.html"
    out_path.write_text(html, encoding="utf-8")
    print(f"[OK] Built GitHub Pages interactive dashboard -> {out_path}")
    return out_path


if __name__ == "__main__":
    build_html()
