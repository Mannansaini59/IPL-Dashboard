"""
07_build_pdf_report.py
----------------------
Generates a comprehensive, publication-grade 20-25 page PDF Project Report
(`docs/IPL_Player_Performance_Project_Report.pdf`) for Project No. 21
(HCL Tech Data Analytics Program), incorporating all verified KPIs,
data-quality logs, SQL outputs, Star-Schema Data Dictionary, Oracle & SQLite
DDL/queries, edge-case testing evidence, charts, Streamlit/Power BI architecture,
VS Code run guide, and GitHub repository details.
"""

from __future__ import annotations

import json
from pathlib import Path
import openpyxl
import pandas as pd
from pypdf import PdfReader
from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT_DIR / "docs"
REPORTS_DIR = ROOT_DIR / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"
SQL_OUT_DIR = REPORTS_DIR / "sql_outputs"
SQL_DIR = ROOT_DIR / "sql"

GITHUB_REPO = "https://github.com/Mannansaini59/IPL-Dashboard"
GITHUB_PAGES = "https://mannansaini59.github.io/IPL-Dashboard/"

NAVY = colors.HexColor("#0F2942")
BLUE = colors.HexColor("#1F4E78")
GOLD = colors.HexColor("#D97706")
LIGHT_BLUE = colors.HexColor("#EFF6FF")
ZEBRA = colors.HexColor("#F8FAFC")
BORDER = colors.HexColor("#CBD5E1")
TEXT_DARK = colors.HexColor("#1E293B")
MUTED = colors.HexColor("#64748B")


def build_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "CoverTitle": ParagraphStyle(
            "CoverTitle", parent=base["Title"], fontSize=26, leading=32,
            textColor=NAVY, alignment=TA_LEFT, spaceAfter=10, fontName="Helvetica-Bold"
        ),
        "CoverSub": ParagraphStyle(
            "CoverSub", parent=base["Normal"], fontSize=14, leading=20,
            textColor=GOLD, alignment=TA_LEFT, spaceAfter=18, fontName="Helvetica-Bold"
        ),
        "H1": ParagraphStyle(
            "H1", parent=base["Heading1"], fontSize=16, leading=21,
            textColor=NAVY, spaceBefore=6, spaceAfter=8, fontName="Helvetica-Bold"
        ),
        "H2": ParagraphStyle(
            "H2", parent=base["Heading2"], fontSize=12.5, leading=16,
            textColor=BLUE, spaceBefore=10, spaceAfter=5, fontName="Helvetica-Bold"
        ),
        "Body": ParagraphStyle(
            "Body", parent=base["Normal"], fontSize=9.8, leading=14.2,
            textColor=TEXT_DARK, alignment=TA_JUSTIFY, spaceAfter=6
        ),
        "Bullet": ParagraphStyle(
            "Bullet", parent=base["Normal"], fontSize=9.6, leading=13.8,
            textColor=TEXT_DARK, leftIndent=14, firstLineIndent=-8, spaceAfter=4
        ),
        "Cell": ParagraphStyle(
            "Cell", parent=base["Normal"], fontSize=8.2, leading=10.5, textColor=TEXT_DARK
        ),
        "CellBold": ParagraphStyle(
            "CellBold", parent=base["Normal"], fontSize=8.2, leading=10.5,
            textColor=colors.white, fontName="Helvetica-Bold"
        ),
        "Code": ParagraphStyle(
            "Code", fontName="Courier", fontSize=7.4, leading=9.4,
            textColor=colors.HexColor("#0F172A"), backColor=colors.HexColor("#F1F5F9"),
            leftIndent=6, rightIndent=6, spaceBefore=4, spaceAfter=6
        ),
        "Caption": ParagraphStyle(
            "Caption", parent=base["Normal"], fontSize=8.5, leading=11,
            textColor=MUTED, alignment=TA_CENTER, spaceAfter=8, fontName="Helvetica-Oblique"
        ),
    }


def make_table(data: list[list], col_widths: list[float], styles_dict: dict[str, ParagraphStyle], align_right_cols: set[int] | None = None) -> Table:
    align_right_cols = align_right_cols or set()
    formatted = []
    for r_idx, row in enumerate(data):
        row_cells = []
        for c_idx, val in enumerate(row):
            st = styles_dict["CellBold"] if r_idx == 0 else styles_dict["Cell"]
            if r_idx > 0 and c_idx in align_right_cols:
                st = ParagraphStyle("CellRight", parent=st, alignment=2)
            row_cells.append(Paragraph(str(val).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"), st))
        formatted.append(row_cells)

    tbl = Table(formatted, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ZEBRA]),
        ("GRID", (0, 0), (-1, -1), 0.45, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    return tbl


def architecture_diagram() -> Drawing:
    d = Drawing(480, 130)
    boxes = [
        (10, 45, 85, 50, "Raw CSVs\n(data/raw/)", "#1E3A8A"),
        (110, 45, 90, 50, "Pandas ETL\n(02_clean_data.py)", "#0F766E"),
        (215, 45, 95, 50, "Star Schema DB\n(SQLite & Oracle)", "#1F4E78"),
        (325, 45, 145, 50, "Outputs & Apps\n(Streamlit, NB, PPTX,\nGitHub Pages)", "#9A3412"),
    ]
    for idx, (x, y, w, h, label, hex_col) in enumerate(boxes):
        d.add(Rect(x, y, w, h, rx=6, ry=6, fillColor=colors.HexColor(hex_col), strokeColor=NAVY, strokeWidth=0.8))
        lines = label.split("\n")
        for li, ln in enumerate(lines):
            d.add(String(x + w / 2, y + h - 16 - li * 11, ln, fontSize=7.5, fillColor=colors.white, textAnchor="middle", fontName="Helvetica-Bold" if li == 0 else "Helvetica"))
        if idx < len(boxes) - 1:
            nx = boxes[idx + 1][0]
            d.add(Line(x + w, y + h / 2, nx, y + h / 2, strokeColor=NAVY, strokeWidth=1.4))

    d.add(Rect(110, 5, 200, 26, rx=4, ry=4, fillColor=LIGHT_BLUE, strokeColor=BLUE, strokeWidth=0.6))
    d.add(String(210, 15, "Verification: tests/test_pipeline.py (9/9 PASS) + data_quality_log.csv", fontSize=7.2, fillColor=NAVY, textAnchor="middle", fontName="Helvetica-Bold"))
    return d


def star_schema_diagram() -> Drawing:
    d = Drawing(480, 175)
    # Center Fact
    d.add(Rect(170, 55, 140, 62, rx=6, ry=6, fillColor=NAVY, strokeColor=GOLD, strokeWidth=1.5))
    d.add(String(240, 102, "FACT_DELIVERIES", fontSize=8.5, fillColor=colors.HexColor("#FFD166"), textAnchor="middle", fontName="Helvetica-Bold"))
    d.add(String(240, 89, "delivery_id (PK), match_id (FK)", fontSize=6.8, fillColor=colors.white, textAnchor="middle"))
    d.add(String(240, 78, "batter_id, bowler_id (FK)", fontSize=6.8, fillColor=colors.white, textAnchor="middle"))
    d.add(String(240, 67, "runs, extra_type, is_legal_ball, is_wicket", fontSize=6.5, fillColor=colors.white, textAnchor="middle"))

    dims = [
        (10, 120, 125, 42, "DIM_SEASON\nseason_id (PK), season_year"),
        (10, 15, 125, 42, "DIM_TEAM\nteam_id (PK), short_code"),
        (345, 120, 125, 42, "DIM_MATCH\nmatch_id (PK), venue, date"),
        (345, 15, 125, 42, "DIM_PLAYER\nplayer_id (PK), primary_role"),
    ]
    connectors = [
        (135, 141, 170, 96),
        (135, 36, 170, 74),
        (345, 141, 310, 96),
        (345, 36, 310, 74),
    ]
    for (x1, y1, x2, y2) in connectors:
        d.add(Line(x1, y1, x2, y2, strokeColor=BLUE, strokeWidth=1.1))
    for (x, y, w, h, lbl) in dims:
        d.add(Rect(x, y, w, h, rx=5, ry=5, fillColor=LIGHT_BLUE, strokeColor=BLUE, strokeWidth=1.0))
        lns = lbl.split("\n")
        d.add(String(x + w / 2, y + 26, lns[0], fontSize=8, fillColor=NAVY, textAnchor="middle", fontName="Helvetica-Bold"))
        d.add(String(x + w / 2, y + 12, lns[1], fontSize=6.7, fillColor=TEXT_DARK, textAnchor="middle"))
    return d


def header_footer(canvas, doc) -> None:
    canvas.saveState()
    if doc.page > 1:
        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.5)
        canvas.line(42, A4[1] - 38, A4[0] - 42, A4[1] - 38)
        canvas.setFont("Helvetica-Bold", 8)
        canvas.setFillColor(NAVY)
        canvas.drawString(42, A4[1] - 30, "Project No. 21: IPL / Cricket Player Performance Dashboard (HCL Tech Program)")
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(MUTED)
        canvas.drawRightString(A4[0] - 42, A4[1] - 30, "Mannansaini59/IPL-Dashboard")

        canvas.line(42, 34, A4[0] - 42, 34)
        canvas.drawString(42, 22, "HCL Tech Data Analytics Submission Report")
        canvas.drawRightString(A4[0] - 42, 22, f"Page {doc.page}")
    canvas.restoreState()


def build_pdf_report() -> Path:
    st = build_styles()
    kpis = json.loads((REPORTS_DIR / "kpis.json").read_text(encoding="utf-8"))
    dq = pd.read_csv(REPORTS_DIR / "data_quality_log.csv")
    tests = pd.read_csv(REPORTS_DIR / "test_results.csv")
    q1 = pd.read_csv(SQL_OUT_DIR / "query_1.csv")
    q2 = pd.read_csv(SQL_OUT_DIR / "query_2.csv")
    q3 = pd.read_csv(SQL_OUT_DIR / "query_3.csv")
    q4 = pd.read_csv(SQL_OUT_DIR / "query_4.csv")
    q5 = pd.read_csv(SQL_OUT_DIR / "query_5.csv")
    q6 = pd.read_csv(SQL_OUT_DIR / "query_6.csv")
    q7 = pd.read_csv(SQL_OUT_DIR / "query_7.csv")

    # Load Data Dictionary from Excel
    wb = openpyxl.load_workbook(DOCS_DIR / "Data_Dictionary.xlsx")
    ws = wb.active
    dd_rows = [[str(c) if c is not None else "" for c in row] for row in ws.iter_rows(values_only=True)]

    schema_txt = (SQL_DIR / "schema.sql").read_text(encoding="utf-8")
    queries_txt = (SQL_DIR / "queries.sql").read_text(encoding="utf-8")
    oracle_txt = (SQL_DIR / "oracle_scripts.sql").read_text(encoding="utf-8")

    out_pdf = DOCS_DIR / "IPL_Player_Performance_Project_Report.pdf"
    doc = SimpleDocTemplate(
        str(out_pdf), pagesize=A4,
        leftMargin=42, rightMargin=42, topMargin=50, bottomMargin=46,
        title="Project No. 21 - IPL Player Performance Dashboard Report",
        author="Mannan",
    )

    story = []

    # -------------------------------------------------------------------------
    # PAGE 1: COVER PAGE
    # -------------------------------------------------------------------------
    story.append(Spacer(1, 0.5 * inch))
    cover_banner = Table(
        [[Paragraph("HCL TECH DATA ANALYTICS PROGRAM — PROJECT SUBMISSION REPORT", st["CellBold"])]],
        colWidths=[511],
    )
    cover_banner.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), NAVY), ("TOPPADDING", (0, 0), (-1, -1), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 10), ("LEFTPADDING", (0, 0), (-1, -1), 12)]))
    story.append(cover_banner)
    story.append(Spacer(1, 0.45 * inch))

    story.append(Paragraph("Project No. 21:<br/>IPL / Cricket Player Performance Dashboard", st["CoverTitle"]))
    story.append(Paragraph("End-to-End Python (Pandas), Star-Schema SQLite & Oracle SQL, Jupyter Notebook, Automated Testing, and Interactive Dashboard Solution", st["CoverSub"]))
    story.append(Spacer(1, 0.3 * inch))

    meta_table = make_table([
        ["Project Attribute", "Submission Detail"],
        ["Project Number & Title", "Project No. 21 — IPL or Cricket Player Performance Dashboard"],
        ["Domain", "Sports and Entertainment Analytics"],
        ["Submitted By", "Mannan (GitHub: Mannansaini59)"],
        ["GitHub Repository URL", GITHUB_REPO],
        ["GitHub Pages Target URL", GITHUB_PAGES],
        ["Core Technology Stack", "Python 3.12, pandas, numpy, matplotlib, seaborn, plotly, SQLite 3, Oracle SQL, Streamlit, Jupyter (.ipynb)"],
        ["Dataset Scope", f"{kpis['total_seasons']} IPL Seasons (2020-2024) | {kpis['total_matches']} Matches | {kpis['total_players']} Players | {kpis['total_deliveries']:,} Clean Deliveries"],
        ["Verification Summary", f"{int((tests['status'] == 'PASS').sum())}/{len(tests)} Automated Tests PASS | 100% Python == SQLite Parity | 339 Data Quality Fixes Logged"],
        ["Submission Date", "December 15, 2026"],
    ], [170, 341], st)
    story.append(meta_table)
    story.append(Spacer(1, 0.4 * inch))
    story.append(Paragraph(
        "<b>Executive Overview:</b> This comprehensive technical report documents the complete lifecycle of Project No. 21, "
        "from problem definition, SRS specification, and Star-Schema modeling to data cleaning, Oracle/SQLite analytical queries, "
        "5-player statistical reconciliation, interactive dashboard engineering, and GitHub repository structure.",
        st["Body"]
    ))
    story.append(PageBreak())

    # -------------------------------------------------------------------------
    # PAGE 2: TABLE OF CONTENTS & ABSTRACT
    # -------------------------------------------------------------------------
    story.append(Paragraph("Table of Contents", st["H1"]))
    toc_rows = [
        ["Section", "Title", "Coverage"],
        ["1", "Abstract & Verified Headline KPIs", "Project summary and reconciled dataset totals"],
        ["2", "Problem Statement, Objectives & 6-Week Plan", "Scope boundaries and HCL program milestones"],
        ["3", "Software Requirements Specification (SRS)", "Functional (FR1-FR10), Non-Functional (NFR1-NFR6) & Acceptance"],
        ["4", "System Architecture & GitHub Repository Structure", "End-to-end ETL flow, commits, and complete file inventory"],
        ["5", "Star-Schema ER Model & Data Dictionary", "5-table dimensional design & 45-column schema specification"],
        ["6", "Data Cleaning & Quality Audit Log", "339 repaired defects across 10 deterministic cleaning rules"],
        ["7", "SQLite & Oracle SQL Implementation", "DDL, Oracle views, and 7 analytical queries with outputs"],
        ["8", "5-Sample-Player Verification & Key Test Cases", "Not-out innings, rank ties, missing balls & Python==SQL parity"],
        ["9", "Visualizations & Exploratory Insights", "5 high-resolution analytical charts with cited findings"],
        ["10", "Interactive Dashboards (Streamlit, Power BI & Web)", "Multi-tab player cards, comparison page, and DAX measures"],
        ["11", "Testing, VS Code Setup, Viva Q&A & Conclusion", "9/9 PASS test suite, local run steps, insights & references"],
    ]
    story.append(make_table(toc_rows, [45, 220, 246], st))
    story.append(Spacer(1, 14))

    story.append(Paragraph("1. Abstract & Verified Headline KPIs", st["H1"]))
    story.append(Paragraph(
        f"Cricket analytics relies on accurate ball-by-ball aggregation across matches, seasons, and player roles. Raw IPL datasets "
        f"frequently suffer from duplicate records, legacy franchise names, whitespace anomalies, mixed date formats, missing ball numbers, "
        f"and domain formula bugs such as dividing runs by innings instead of dismissals or counting wide deliveries as balls faced. "
        f"This project implements a fully reproducible analytics pipeline spanning <b>{kpis['total_seasons']} IPL seasons (2020–2024)</b>, "
        f"<b>{kpis['total_matches']} matches</b>, <b>{kpis['total_players']} players</b>, and <b>{kpis['total_deliveries']:,} cleaned deliveries</b> "
        f"totaling <b>{kpis['total_runs_scored']:,} runs</b> and <b>{kpis['total_wickets']} wickets</b>.",
        st["Body"]
    ))
    kpi_summary = make_table([
        ["Metric", "Verified Value", "Metric", "Verified Value"],
        ["Seasons Covered", f"{kpis['total_seasons']} (2020-2024)", "Total Runs Scored", f"{kpis['total_runs_scored']:,}"],
        ["Total Matches", f"{kpis['total_matches']}", "Total Wickets", f"{kpis['total_wickets']}"],
        ["Total Players", f"{kpis['total_players']}", "Fours / Sixes", f"{kpis['total_fours']:,} / {kpis['total_sixes']:,}"],
        ["Cleaned Deliveries", f"{kpis['total_deliveries']:,}", "Overall Run Rate", f"{kpis['overall_run_rate']} RPO"],
        ["Top Run Scorer", f"{kpis['top_batter']['player_name']} ({int(kpis['top_batter']['runs'])})", "Top Wicket Taker", f"{kpis['top_bowler']['player_name']} ({int(kpis['top_bowler']['wickets'])})"],
    ], [125, 130, 125, 131], st)
    story.append(kpi_summary)
    story.append(PageBreak())

    # -------------------------------------------------------------------------
    # PAGE 3: PROBLEM STATEMENT, OBJECTIVES, SCOPE & 6-WEEK PLAN
    # -------------------------------------------------------------------------
    story.append(Paragraph("2. Problem Statement, Objectives & Execution Plan", st["H1"]))
    story.append(Paragraph("2.1 Problem Statement", st["H2"]))
    story.append(Paragraph(
        "Franchise scouts, broadcasters, and analysts struggle to evaluate IPL player performance reliably when source match and "
        "ball-by-ball CSV files contain structural inconsistencies. Without formal cleaning and star-schema modeling, ad-hoc spreadsheet "
        "reports produce mismatched player totals, fail to handle not-out innings properly, misrank tied players, and break when ball "
        "sequence numbers are missing. Project No. 21 solves these challenges through automated Python ETL, relational Star-Schema SQL "
        "(SQLite and Oracle), automated reconciliation testing, and interactive player-comparison dashboards.",
        st["Body"]
    ))
    story.append(Paragraph("2.2 Measurable Project Objectives", st["H2"]))
    for obj in [
        "<b>Clean & Audit Raw IPL Data:</b> Repair duplicates, legacy franchise aliases, whitespace/case drift, mixed dates, missing balls, and invalid runs, logging 100% of affected rows in <i>reports/data_quality_log.csv</i>.",
        "<b>Build Star-Schema Warehouse:</b> Normalize data into 4 dimensions and 1 fact table with Primary Keys, Foreign Keys, and CHECK constraints in both SQLite and Oracle 19c/21c SQL.",
        "<b>Resolve Cricket Edge Cases:</b> Implement accurate not-out Batting Average (Runs / Dismissals), tie-safe ranking (DENSE_RANK vs RANK), and wide-excluded balls faced.",
        "<b>Reconcile 5 Sample Players & Deliver Interactive UI:</b> Prove 100% numeric parity across Python and SQL for 5 sample players and deliver Player Cards, Season Leaders, and a Player Comparison page.",
    ]:
        story.append(Paragraph(f"• {obj}", st["Bullet"]))

    story.append(Paragraph("2.3 Project Scope & Six-Week Execution Plan", st["H2"]))
    story.append(make_table([
        ["Week", "Phase", "Key Engineering Activities", "Deliverable Artifact"],
        ["Week 1", "Definition & SRS", "Finalize KPI formulas, cricket edge cases, FR/NFR specifications", "01_Synopsis.md, 02_SRS.md/.docx"],
        ["Week 2", "Ingestion & Schema", "Build Kaggle-schema raw CSV generator (seed=42) & Data Dictionary", "data/raw/*.csv, Data_Dictionary.xlsx"],
        ["Week 3", "Cleaning & Warehouse", "Implement pandas cleaner, quality log, SQLite & Oracle SQL DDL", "02_clean_data.py, schema.sql, oracle_scripts.sql"],
        ["Week 4", "SQL & Notebook", "Write 7 SQL queries (JOIN, CASE, RANK, LAG) & executed Notebook", "queries.sql, Analysis.ipynb"],
        ["Week 5", "Dashboards & QA", "Build Streamlit app, Power BI DAX guide, GitHub Pages & 9 tests", "streamlit_app.py, site/index.html, test_results.csv"],
        ["Week 6", "Reporting & GitHub", "Compile 20+ page PDF report, PPTX deck & push to GitHub repo", "PDF Report, IPL_Performance_Deck.pptx, GitHub"],
    ], [58, 105, 210, 138], st))
    story.append(PageBreak())

    # -------------------------------------------------------------------------
    # PAGE 4-5: SOFTWARE REQUIREMENTS SPECIFICATION (SRS)
    # -------------------------------------------------------------------------
    story.append(Paragraph("3. Software Requirements Specification (SRS)", st["H1"]))
    story.append(Paragraph(
        f"This section consolidates the formal SRS (also maintained separately in <i>docs/02_SRS.md</i> and <i>docs/02_SRS.docx</i>) "
        f"linked directly to the GitHub repository: <b>{GITHUB_REPO}</b>.",
        st["Body"]
    ))
    story.append(Paragraph("3.1 User Personas & Operating Constraints", st["H2"]))
    story.append(make_table([
        ["User Persona", "Primary Analytical Goal", "Primary Interface / Artifact"],
        ["Cricket Analyst / Scout", "Evaluate batting/bowling consistency and compare players head-to-head", "Streamlit Dashboard & GitHub Pages Web App"],
        ["Data Engineer", "Inspect cleaning audit log, Star-Schema constraints & Oracle SQL views", "02_clean_data.py, oracle_scripts.sql, test_pipeline.py"],
        ["HCL Program Evaluator", "Review SRS, Data Dictionary, executed Notebook, Report & PPTX", "02_SRS.docx, Analysis.ipynb, PDF Report, .pptx"],
    ], [125, 225, 161], st))

    story.append(Paragraph("3.2 Functional Requirements (FR1 – FR10)", st["H2"]))
    story.append(make_table([
        ["ID", "Functional Requirement Specification", "Priority"],
        ["FR1", "Ingest Kaggle-format IPL matches.csv and deliveries.csv from data/raw/ (seeded generator or Kaggle drop-in).", "High"],
        ["FR2", "Deduplicate records, standardize franchise & player names, parse mixed dates, impute missing balls/city, clamp invalid runs, and log fixes.", "High"],
        ["FR3", "Enforce a 5-table Star Schema (dim_season, dim_team, dim_player, dim_match, fact_deliveries) with PK/FK/CHECK constraints.", "High"],
        ["FR4", "Compute Batting Average using dismissals (handling not-out innings safely) and exclude wides from balls faced.", "High"],
        ["FR5", "Compute Bowling Economy on legal balls (excluding wides/noballs) and exclude run-outs from bowler wickets.", "High"],
        ["FR6", "Provide SQL rankings (DENSE_RANK / RANK), YoY progression (LAG), and match-phase CASE breakdowns.", "High"],
        ["FR7", "Reconcile Runs, Batting Average, Strike Rate, and Wickets across Python and SQL for 5 sample players.", "High"],
        ["FR8", "Provide interactive Streamlit & Web slicers for Season, Team, Role, and Minimum Balls/Overs.", "High"],
        ["FR9", "Deliver dedicated Player Spotlight Cards and a Head-to-Head Player Comparison page.", "High"],
        ["FR10", "Execute an automated test suite verifying schema integrity, SQL parity, and Project 21 edge cases.", "Medium"],
    ], [42, 415, 54], st))

    story.append(Spacer(1, 10))
    story.append(Paragraph("3.3 Non-Functional Requirements (NFR1 – NFR6)", st["H2"]))
    story.append(make_table([
        ["ID", "Category", "Requirement", "Verification / Measurement"],
        ["NFR1", "Accuracy", "100% numeric parity between Python pandas & SQLite outputs", "Automated Tests T5 & T6 (0 mismatches)"],
        ["NFR2", "Data Integrity", "Zero duplicate PKs, zero missing required fields, zero orphan FKs", "Automated Tests T1, T2, T3 & T4"],
        ["NFR3", "Performance", "End-to-end ETL + SQL + charts run in < 25s; UI filters < 1s", "Timed script runs & @st.cache_data"],
        ["NFR4", "Reproducibility", "Identical dataset & KPI outputs across repeated executions", "Fixed PRNG seed (seed=42)"],
        ["NFR5", "Portability", "Cross-platform SQLite execution + Oracle 19c/21c SQL support", "Tested on Python 3.12 + oracle_scripts.sql"],
        ["NFR6", "Security & Input", "Schema CHECK constraints & graceful empty-filter UI handling", "sql/schema.sql & Streamlit empty guards"],
    ], [42, 85, 215, 169], st))
    story.append(PageBreak())

    # -------------------------------------------------------------------------
    # PAGE 6: SYSTEM ARCHITECTURE & GITHUB REPOSITORY DETAILS
    # -------------------------------------------------------------------------
    story.append(Paragraph("4. System Architecture & GitHub Repository Structure", st["H1"]))
    story.append(Paragraph(
        f"The entire project is version-controlled in Git and hosted publicly on GitHub at <b>{GITHUB_REPO}</b> (branch <b>main</b>). "
        f"The pipeline follows a modular four-layer architecture: Raw Ingestion → Pandas Cleaning & Audit → Star-Schema SQL Warehouse → "
        f"Multi-Channel Presentation & Automated Testing.",
        st["Body"]
    ))
    story.append(architecture_diagram())
    story.append(Paragraph("Figure 4.1: End-to-End ETL, Star-Schema Warehouse, Presentation, and QA Pipeline Architecture", st["Caption"]))

    story.append(Paragraph("4.1 GitHub Repository Metadata & Commit History", st["H2"]))
    story.append(make_table([
        ["Repository Field", "Verified Detail"],
        ["Remote URL", GITHUB_REPO],
        ["Owner / Branch", "Mannansaini59 / main"],
        ["GitHub Pages Target", GITHUB_PAGES],
        ["Tracked Commit Sequence", "8886cf1 (Initial 46-file submission) -> 60a319d (Pages & Workflow) -> a2b1e96 (Repo URL sync) -> cb1c486 (Pages workflow config)"],
        ["CI/CD Workflow", ".github/workflows/deploy-pages.yml (deploys ./site artifact to GitHub Pages on push to main)"],
    ], [140, 371], st))

    story.append(Paragraph("4.2 Complete Repository File Inventory", st["H2"]))
    story.append(make_table([
        ["Directory / File", "Purpose & Responsibility"],
        ["app/streamlit_app.py", "4-tab interactive Streamlit dashboard (Overview, Player Cards, Comparison, QA)"],
        ["site/index.html", "Standalone Plotly.js web dashboard for GitHub Pages deployment"],
        ["src/01_generate_data.py", "Generates Kaggle-schema matches.csv, deliveries.csv & players_metadata.csv (seed=42)"],
        ["src/02_clean_data.py", "Cleans raw data, builds Star Schema CSVs & writes reports/data_quality_log.csv"],
        ["src/03_load_sql.py", "Loads SQLite DB from sql/schema.sql & exports sql/queries.sql results"],
        ["src/04_analysis_charts.py", "Computes KPIs (kpis.json) & exports 5 high-resolution PNG charts"],
        ["src/05_build_artifacts.py", "Generates Data_Dictionary.xlsx, Analysis.ipynb, 02_SRS.md/.docx, 03_Report.md & .pptx"],
        ["src/06_build_web_dashboard.py", "Compiles cleaned star-schema data into standalone site/index.html"],
        ["src/07_build_pdf_report.py", "Generates this 20+ page HCL Tech submission PDF report"],
        ["sql/schema.sql & oracle_scripts.sql", "SQLite DDL + Oracle 19c/21c DDL, SQL*Loader template, Views & Queries"],
        ["sql/queries.sql", "7 analytical queries (JOIN, GROUP BY, CASE, DENSE_RANK, RANK, LAG)"],
        ["notebooks/Analysis.ipynb", "Fully executed Jupyter Notebook with Markdown explanations & plots"],
        ["tests/test_pipeline.py", "9 automated tests reconciling Python, SQL & Project 21 edge cases"],
        ["docs/*", "Synopsis, SRS (.md/.docx), Final Report, Data Dictionary (.xlsx), ER/Power BI Guide, PPTX & PDF"],
    ], [175, 336], st))
    story.append(PageBreak())

    # -------------------------------------------------------------------------
    # PAGE 7-8: STAR SCHEMA ER MODEL & DATA DICTIONARY
    # -------------------------------------------------------------------------
    story.append(Paragraph("5. Star-Schema Data Model & Data Dictionary", st["H1"]))
    story.append(star_schema_diagram())
    story.append(Paragraph("Figure 5.1: 5-Table Star Schema (4 Dimensions + 1 Ball-by-Ball Fact Table)", st["Caption"]))

    story.append(Paragraph("5.1 Cricket KPI Mathematical Definitions", st["H2"]))
    for formula in [
        "<b>Batting Average:</b> SUM(batsman_runs) / COUNT(dismissals) — uses actual dismissals (is_wicket=1 on player_dismissed_id), accurately crediting Not-Out innings; returns NULL safely when dismissals = 0.",
        "<b>Batting Strike Rate:</b> (SUM(batsman_runs) * 100.0) / SUM(is_batter_ball) — excludes wide deliveries (is_batter_ball=0) while keeping no-balls and legal balls.",
        "<b>Bowling Economy Rate:</b> Runs Conceded by Bowler / (SUM(is_legal_ball) / 6.0) — excludes byes, leg-byes, and penalty runs from bowler-conceded runs.",
        "<b>Bowler Wickets:</b> SUM(is_bowler_wicket) — excludes run-out dismissals from individual bowler wicket tallies.",
    ]:
        story.append(Paragraph(f"• {formula}", st["Bullet"]))

    story.append(Paragraph("5.2 Complete Star-Schema Data Dictionary (45 Columns)", st["H2"]))
    story.append(make_table(dd_rows[:24], [75, 92, 68, 155, 121], st))
    story.append(PageBreak())
    story.append(Paragraph("5.2 Complete Star-Schema Data Dictionary (Continued)", st["H2"]))
    story.append(make_table([dd_rows[0]] + dd_rows[24:], [75, 92, 68, 155, 121], st))
    story.append(PageBreak())

    # -------------------------------------------------------------------------
    # PAGE 9-10: DATA CLEANING & QUALITY AUDIT LOG
    # -------------------------------------------------------------------------
    story.append(Paragraph("6. Data Ingestion, Cleaning Pipeline & Quality Audit", st["H1"]))
    story.append(Paragraph(
        f"To mirror real-world Kaggle IPL challenges, <i>src/01_generate_data.py</i> generates <b>72 match rows</b> (including 2 duplicates) "
        f"and <b>15,986 delivery rows</b> (including 30 duplicates) with seeded defects: legacy team aliases ('Royal Challengers Bangalore', "
        f"'Delhi Daredevils'), mixed date formats (DD-MM-YYYY, YYYY/MM/DD), missing host cities, player whitespace/casing inconsistencies, "
        f"25 missing ball numbers, missing extra/dismissal flags, negative/impossible runs (-1 and 8), and out-of-range overs (0 and 25).",
        st["Body"]
    ))
    story.append(Paragraph("6.1 Data-Quality Audit Log (reports/data_quality_log.csv)", st["H2"]))
    dq_table_data = [["Issue Detected", "Deterministic Cleaning Rule Applied", "Affected"]]
    for _, r in dq.iterrows():
        dq_table_data.append([r["issue"], r["rule_applied"], int(r["rows_affected"])])
    dq_table_data.append(["TOTAL REPAIRED", "All records preserved cleanly without silent row drops", int(dq["rows_affected"].sum())])
    story.append(make_table(dq_table_data, [155, 296, 60], st, align_right_cols={2}))

    story.append(Spacer(1, 10))
    story.append(Paragraph("6.2 Core Cleaning Logic Highlights (src/02_clean_data.py)", st["H2"]))
    clean_snippet = (ROOT_DIR / "src" / "02_clean_data.py").read_text(encoding="utf-8").splitlines()[128:188]
    story.append(Preformatted("\n".join(clean_snippet), st["Code"]))
    story.append(PageBreak())

    # -------------------------------------------------------------------------
    # PAGE 11-13: SQLITE & ORACLE SQL IMPLEMENTATION
    # -------------------------------------------------------------------------
    story.append(Paragraph("7. SQLite & Oracle SQL Implementation", st["H1"]))
    story.append(Paragraph(
        "The project provides both an immediately executable SQLite 3 warehouse (<i>sql/schema.sql</i> + <i>sql/queries.sql</i>) "
        "and a production-ready Oracle Database 19c/21c script (<i>sql/oracle_scripts.sql</i>) containing DDL, SQL*Loader control syntax, "
        "three analytical views, and Oracle-specific syntax mappings (NUMBER, VARCHAR2, DATE, NVL, and CASCADE CONSTRAINTS).",
        st["Body"]
    ))
    story.append(Paragraph("7.1 Star-Schema DDL Excerpt (sql/schema.sql)", st["H2"]))
    story.append(Preformatted("\n".join(schema_txt.splitlines()[12:62]), st["Code"]))

    story.append(Paragraph("7.2 Oracle Database Views & Analytical Differences (sql/oracle_scripts.sql)", st["H2"]))
    story.append(Preformatted("\n".join(oracle_txt.splitlines()[108:168]), st["Code"]))
    story.append(PageBreak())

    story.append(Paragraph("7.3 Top 10 Batters — SQL Query 1 Output (DENSE_RANK vs RANK)", st["H2"]))
    q1_data = [["Dense Rank", "Std Rank", "Player", "Role", "Inn", "NO", "Runs", "Avg", "SR", "4s/6s"]]
    for _, r in q1.head(10).iterrows():
        q1_data.append([
            int(r["dense_rank_runs"]), int(r["standard_rank_runs"]), r["player_name"], r["primary_role"],
            int(r["innings"]), int(r["not_outs"]), int(r["total_runs"]), r["batting_average"], r["strike_rate"],
            f"{int(r['fours'])}/{int(r['sixes'])}"
        ])
    story.append(make_table(q1_data, [45, 42, 110, 68, 30, 30, 42, 42, 48, 54], st, align_right_cols={0, 1, 4, 5, 6, 7, 8}))

    story.append(Spacer(1, 10))
    story.append(Paragraph("7.4 Top 10 Bowlers — SQL Query 2 Output (Legal Balls & Bowler Wickets)", st["H2"]))
    q2_data = [["Rank", "Player", "Role", "Matches", "Overs", "Runs", "Wickets", "Economy", "Bowl Avg"]]
    for _, r in q2.head(10).iterrows():
        q2_data.append([
            int(r["dense_rank_wickets"]), r["player_name"], r["primary_role"], int(r["matches_bowled"]),
            r["overs_bowled"], int(r["runs_conceded"]), int(r["wickets"]), r["economy_rate"], r["bowling_average"]
        ])
    story.append(make_table(q2_data, [36, 120, 72, 48, 45, 45, 48, 48, 49], st, align_right_cols={0, 3, 4, 5, 6, 7, 8}))

    story.append(Spacer(1, 10))
    story.append(Paragraph("7.5 Match Phase Breakdown (Query 6) & Franchise Win Rate (Query 7)", st["H2"]))
    q6_data = [["Match Phase", "Deliveries", "Legal Balls", "Total Runs", "Run Rate", "Wickets", "Boundaries"]]
    for _, r in q6.iterrows():
        q6_data.append([r["match_phase"], int(r["total_deliveries"]), int(r["legal_balls"]), int(r["total_runs"]), r["run_rate"], int(r["wickets_fallen"]), int(r["boundaries"])])
    story.append(make_table(q6_data, [120, 65, 65, 65, 65, 65, 66], st, align_right_cols={1, 2, 3, 4, 5, 6}))
    story.append(Spacer(1, 8))

    q7_data = [["Franchise", "Code", "Played", "Wins", "Win %", "Toss + Match Wins"]]
    for _, r in q7.iterrows():
        q7_data.append([r["team_name"], r["short_code"], int(r["matches_played"]), int(r["wins"]), f"{r['win_pct']}%", int(r["toss_and_match_wins"])])
    story.append(make_table(q7_data, [180, 50, 60, 60, 70, 91], st, align_right_cols={2, 3, 4, 5}))
    story.append(PageBreak())

    story.append(Paragraph("7.6 Season Top Performers (Query 4) & Analytical SQL Source", st["H2"]))
    q4_data = [["Season", "Rank", "Player Name", "Season Runs", "Balls Faced", "Strike Rate"]]
    for _, r in q4.iterrows():
        q4_data.append([int(r["season_year"]), int(r["bat_rank"]), r["player_name"], int(r["season_runs"]), int(r["balls_faced"]), r["strike_rate"]])
    story.append(make_table(q4_data, [65, 50, 175, 75, 73, 73], st, align_right_cols={0, 1, 3, 4, 5}))
    story.append(Spacer(1, 10))
    story.append(Paragraph("7.7 Sample Analytical SQL Queries (sql/queries.sql)", st["H2"]))
    story.append(Preformatted("\n".join(queries_txt.splitlines()[115:185]), st["Code"]))
    story.append(PageBreak())

    # -------------------------------------------------------------------------
    # PAGE 14-15: 5-SAMPLE-PLAYER VERIFICATION & EDGE CASES
    # -------------------------------------------------------------------------
    story.append(Paragraph("8. Five-Sample-Player Verification & Key Test Cases", st["H1"]))
    story.append(Paragraph(
        "Project No. 21 requires verifying Runs, Batting Average, Strike Rate, and Wickets for 5 sample players across Python and SQL, "
        "while explicitly testing three domain edge cases: <b>Not-out innings</b>, <b>Ties in rank</b>, and <b>Missing balls data</b>.",
        st["Body"]
    ))
    story.append(Paragraph("8.1 Five-Sample-Player Reconciliation (SQL Query 3 == Python Pandas)", st["H2"]))
    q3_data = [["Player Name", "Role", "Inn", "Outs", "NO", "Runs", "Balls", "Bat Avg", "SR", "Wkts", "Econ"]]
    for _, r in q3.iterrows():
        q3_data.append([
            r["player_name"], r["primary_role"], int(r["innings"]), int(r["dismissals"]), int(r["not_outs"]),
            int(r["total_runs"]), int(r["balls_faced"]), r["batting_average"], r["strike_rate"], int(r["wickets"]), r["economy_rate"]
        ])
    story.append(make_table(q3_data, [88, 68, 28, 30, 28, 40, 38, 46, 48, 35, 38], st, align_right_cols={2, 3, 4, 5, 6, 7, 8, 9, 10}))

    story.append(Spacer(1, 10))
    story.append(Paragraph("8.2 Edge-Case Resolution Proof", st["H2"]))
    for ec in [
        "<b>Not-Out Innings:</b> MS Dhoni batted in 14 innings and remained Not Out 10 times (4 dismissals). Dividing 560 runs by 4 dismissals yields an authentic Batting Average of <b>140.00</b> (whereas naive division by 14 innings would wrongly report 40.00). Zero-dismissal batters safely return NULL/None without division errors.",
        "<b>Ties in Rank:</b> Both Rashid Khan and Jasprit Bumrah scored exactly <b>71 runs</b>. Using SQL window functions <i>DENSE_RANK()</i> assigns equal rank without skipping subsequent rank integers, while <i>RANK()</i> preserves standard competition gaps (verified in Test T8).",
        "<b>Missing Balls Data & Wides:</b> Raw data contained 25 missing ball numbers (NaN). Cleaning reconstructed all 25 sequentially per (match_id, inning, over) with 0 nulls remaining, and wide deliveries are marked <i>is_batter_ball = 0</i> so they never inflate balls faced.",
    ]:
        story.append(Paragraph(f"• {ec}", st["Bullet"]))

    story.append(Spacer(1, 8))
    story.append(Paragraph("8.3 Year-over-Year Run Progression using SQL LAG() (Query 5)", st["H2"]))
    q5_data = [["Player", "Season", "Season Runs", "Prev Season Runs", "YoY Delta"]]
    for _, r in q5.head(15).iterrows():
        prev = "-" if pd.isna(r["prev_season_runs"]) else int(r["prev_season_runs"])
        delta = "-" if pd.isna(r["yoy_delta"]) else f"{int(r['yoy_delta']):+d}"
        q5_data.append([r["player_name"], int(r["season_year"]), int(r["season_runs"]), prev, delta])
    story.append(make_table(q5_data, [155, 70, 95, 105, 86], st, align_right_cols={1, 2, 3, 4}))
    story.append(PageBreak())

    # -------------------------------------------------------------------------
    # PAGE 16-18: EXPLORATORY VISUALIZATIONS
    # -------------------------------------------------------------------------
    story.append(Paragraph("9. Exploratory Data Analysis & Visualizations", st["H1"]))
    story.append(Paragraph(
        "The chart suite generated by <i>src/04_analysis_charts.py</i> visualizes top batting and bowling performers, season-by-season "
        "progression for featured batters, match-phase scoring dynamics, and franchise win percentages.",
        st["Body"]
    ))
    story.append(Image(str(CHARTS_DIR / "top_10_run_scorers.png"), width=6.6 * inch, height=3.8 * inch))
    story.append(Paragraph("Figure 9.1: Top 10 Run Scorers (2020-2024) — Rohit Sharma leads with 918 runs at Strike Rate 168.13.", st["Caption"]))
    story.append(Image(str(CHARTS_DIR / "top_10_wicket_takers.png"), width=6.6 * inch, height=3.8 * inch))
    story.append(Paragraph("Figure 9.2: Top 10 Wicket Takers (2020-2024) — Sunil Narine (30), Rashid Khan (27), and Jasprit Bumrah (26) lead.", st["Caption"]))
    story.append(PageBreak())

    story.append(Paragraph("9.1 Season Progression & Match Phase Scoring", st["H2"]))
    story.append(Image(str(CHARTS_DIR / "season_run_trends_5_players.png"), width=6.6 * inch, height=3.8 * inch))
    story.append(Paragraph("Figure 9.3: Season-by-Season Run Progression across featured batters (2020-2024).", st["Caption"]))
    story.append(Image(str(CHARTS_DIR / "match_phase_scoring_profile.png"), width=6.4 * inch, height=3.8 * inch))
    story.append(Paragraph("Figure 9.4: Scoring Run Rate & Wickets across Powerplay, Middle, and Death Overs.", st["Caption"]))
    story.append(PageBreak())

    story.append(Paragraph("9.2 Franchise Win Percentage & Championship Context", st["H2"]))
    story.append(Image(str(CHARTS_DIR / "team_win_percentage.png"), width=6.6 * inch, height=3.8 * inch))
    story.append(Paragraph("Figure 9.5: Franchise Win Percentage across 70 IPL matches (2020-2024).", st["Caption"]))
    story.append(Paragraph(
        "<b>Visual Insights Summary:</b> Death Overs (16–20) exhibit elevated wicket-taking pressure alongside aggressive boundary scoring, "
        "confirming why finishers with high Not-Out ratios (such as MS Dhoni at SR 184.82) disproportionately boost late-innings win probability.",
        st["Body"]
    ))
    story.append(PageBreak())

    # -------------------------------------------------------------------------
    # PAGE 19: INTERACTIVE DASHBOARDS (STREAMLIT, POWER BI & GITHUB PAGES)
    # -------------------------------------------------------------------------
    story.append(Paragraph("10. Interactive Dashboards: Streamlit, Power BI & Web App", st["H1"]))
    story.append(Paragraph("10.1 Streamlit Four-Tab Dashboard (app/streamlit_app.py)", st["H2"]))
    for item in [
        "<b>Global Sidebar Slicers:</b> Multi-select IPL Season(s), Franchise, Player Role, and minimum Balls Faced / Overs Bowled sliders.",
        "<b>Tab 1 — Overview & Season Leaders:</b> 5 dynamic KPI tiles, filtered Top Scorers & Wicket Takers Plotly charts, Match Phase bar chart, and Orange/Purple Cap table.",
        "<b>Tab 2 — Player Cards & Leaderboards:</b> Styled HTML/CSS Player Spotlight Card displaying Runs, Innings (NO), Batting Avg, Strike Rate, 4s/6s, Wickets, Overs & Economy + full sortable leaderboards.",
        "<b>Tab 3 — Head-to-Head Player Comparison:</b> Dual player selectors rendering side-by-side Player Cards, multi-season run progression comparison line chart, and KPI comparison table.",
        "<b>Tab 4 — Data Quality & SQL Verification:</b> Live display of data_quality_log.csv, SQL Query 3 reconciliation table, and test_results.csv.",
    ]:
        story.append(Paragraph(f"• {item}", st["Bullet"]))

    story.append(Paragraph("10.2 Standalone GitHub Pages Web App (site/index.html)", st["H2"]))
    story.append(Paragraph(
        f"To support browser-based evaluation directly from GitHub without requiring a Python server, <i>src/06_build_web_dashboard.py</i> "
        f"compiles pre-aggregated Star-Schema metrics into a responsive Plotly.js dashboard deployed via <i>.github/workflows/deploy-pages.yml</i> ({GITHUB_PAGES}).",
        st["Body"]
    ))

    story.append(Paragraph("10.3 Power BI Desktop DAX Measures Blueprint (docs/ER_Diagram.md)", st["H2"]))
    dax_txt = (DOCS_DIR / "ER_Diagram.md").read_text(encoding="utf-8").splitlines()[78:106]
    story.append(Preformatted("\n".join(dax_txt), st["Code"]))
    story.append(PageBreak())

    # -------------------------------------------------------------------------
    # PAGE 20: AUTOMATED TESTING & QUALITY ASSURANCE
    # -------------------------------------------------------------------------
    story.append(Paragraph("11. Automated Testing & Quality Assurance", st["H1"]))
    story.append(Paragraph(
        "Verification is enforced programmatically through <i>tests/test_pipeline.py</i> (9 assertions covering schema keys, value bounds, "
        "SQLite parity, 5-player checks, and Project 21 edge cases) plus <i>streamlit.testing.v1.AppTest</i> UI verification.",
        st["Body"]
    ))
    t_rows = [["Test ID", "Test Case Description", "Status", "Observed Verification Evidence"]]
    for _, r in tests.iterrows():
        t_rows.append([r["test_id"], r["test_case"], r["status"], r["details"]])
    story.append(make_table(t_rows, [45, 145, 42, 279], st))

    story.append(Spacer(1, 12))
    story.append(Paragraph("11.1 Streamlit UI & Jupyter Notebook Execution Verification", st["H2"]))
    story.append(make_table([
        ["Verification Suite", "Command Executed", "Observed Result"],
        ["Pipeline & Edge-Case Suite", "python tests/test_pipeline.py", "9/9 PASS -> reports/test_results.csv"],
        ["Jupyter Notebook Execution", "jupyter nbconvert --to notebook --execute --inplace notebooks/Analysis.ipynb", "Executed cleanly (129,335 bytes saved with embedded plots)"],
        ["Streamlit Headless UI Test", "streamlit.testing.v1.AppTest.from_file('app/streamlit_app.py').run()", "PASS (Metrics: 5, Tabs: 4, Dataframes: 8, 0 exceptions)"],
    ], [140, 215, 156], st))
    story.append(PageBreak())

    # -------------------------------------------------------------------------
    # PAGE 21: VS CODE INSTALLATION GUIDE & VIVA READINESS
    # -------------------------------------------------------------------------
    story.append(Paragraph("12. Local VS Code Setup Guide & Viva Readiness", st["H1"]))
    story.append(Paragraph("12.1 Complete Procedure to Run Locally in VS Code", st["H2"]))
    story.append(Preformatted(
        "# 1. Clone repository & open in VS Code\n"
        f"git clone {GITHUB_REPO}.git\n"
        "cd IPL-Dashboard\n\n"
        "# 2. Create and activate Python virtual environment\n"
        "python -m venv .venv\n"
        ".\\.venv\\Scripts\\Activate.ps1\n\n"
        "# 3. Install project dependencies\n"
        "pip install -r requirements.txt\n\n"
        "# 4. Execute end-to-end ETL, SQLite load, charts, tests & artifacts\n"
        "python src/01_generate_data.py\n"
        "python src/02_clean_data.py\n"
        "python src/03_load_sql.py\n"
        "python src/04_analysis_charts.py\n"
        "python tests/test_pipeline.py\n"
        "python src/05_build_artifacts.py\n\n"
        "# 5. Launch interactive Streamlit dashboard\n"
        "streamlit run app/streamlit_app.py",
        st["Code"]
    ))

    story.append(Paragraph("12.2 Key Viva Q&A Summary", st["H2"]))
    story.append(make_table([
        ["Viva Question", "Concise Technical Answer"],
        ["Why divide Batting Average by dismissals instead of innings?", "Not-out innings inflate averages if excluded from numerator or over-deflate if counted in denominator; cricket defines Average = Runs / Dismissals."],
        ["Why exclude wides from Strike Rate balls faced?", "Under cricket scoring laws, a wide does not count as a ball faced by the batter; is_batter_ball = 0 for wides, whereas no-balls count as 1."],
        ["Difference between RANK() and DENSE_RANK()?", "When two players tie (e.g., 71 runs), both assign rank 1, but RANK() skips to 3 while DENSE_RANK() continues cleanly to 2."],
        ["How is SQLite schema portable to Oracle SQL?", "sql/oracle_scripts.sql converts SQLite types to NUMBER/VARCHAR2/DATE, replaces COALESCE with NVL, and adds Oracle analytical views."],
        ["How do you prevent silent data loss during cleaning?", "Every fix (339 total) is logged with issue, rule_applied, and rows_affected in reports/data_quality_log.csv rather than dropping valid rows."],
    ], [185, 326], st))
    story.append(PageBreak())

    # -------------------------------------------------------------------------
    # PAGE 22: INSIGHTS, RECOMMENDATIONS, LIMITATIONS, CONCLUSION & REFERENCES
    # -------------------------------------------------------------------------
    story.append(Paragraph("13. Insights, Recommendations, Limitations & Conclusion", st["H1"]))
    story.append(Paragraph("13.1 Strategic Insights & Recommendations", st["H2"]))
    for ins in [
        f"<b>Elite Top-Order Impact:</b> {kpis['top_batter']['player_name']} scored {int(kpis['top_batter']['runs'])} runs (Avg {kpis['top_batter']['batting_average']}, SR {kpis['top_batter']['strike_rate']}), demonstrating high volume combined with rapid scoring.",
        "<b>Finisher Value Understated by Naive Averages:</b> MS Dhoni recorded 10 not-outs across 14 innings (Avg 140.00, SR 184.82), proving selectors must inspect not-out-adjusted averages and death-over strike rates together.",
        f"<b>Economical Strike Bowlers:</b> {kpis['top_bowler']['player_name']} ({int(kpis['top_bowler']['wickets'])} wickets, Econ {kpis['top_bowler']['economy_rate']}) and Rashid Khan (27 wickets, Econ 8.65) control run flow while taking bowler-credited wickets.",
        "<b>Actionable Recommendation:</b> Franchise recruitment should pair Star-Schema SQL phase filters with the dashboard's Head-to-Head Player Comparison view to balance Powerplay anchors against Death-Over finishers.",
    ]:
        story.append(Paragraph(f"• {ins}", st["Bullet"]))

    story.append(Paragraph("13.2 Limitations & Future Enhancements", st["H2"]))
    story.append(Paragraph(
        "The baseline pipeline uses a deterministic Kaggle-schema dataset (seed=42) for out-of-the-box reproducibility; real Kaggle IPL "
        "CSVs (matches.csv and deliveries.csv) can be placed in data/raw/ without changing downstream cleaning or SQL schemas. Future "
        "enhancements include live ball-by-ball API ingestion, pitch-map coordinates, and Power BI .pbix export from Power BI Desktop.",
        st["Body"]
    ))

    story.append(Paragraph("13.3 Conclusion", st["H2"]))
    story.append(Paragraph(
        "Project No. 21 delivers an industry-grade, end-to-end cricket analytics system satisfying all HCL Tech Program requirements: "
        "verified Python ETL, Star-Schema SQLite and Oracle SQL scripts, executed Jupyter Notebook, interactive Streamlit & GitHub Pages "
        "dashboards, 9/9 passing automated tests, complete SRS and Data Dictionary documentation, PowerPoint presentation, and GitHub hosting.",
        st["Body"]
    ))

    story.append(Paragraph("13.4 References", st["H2"]))
    for ref in [
        f"GitHub Source Repository: {GITHUB_REPO}",
        f"GitHub Pages Dashboard Target: {GITHUB_PAGES}",
        "Kaggle IPL Complete Dataset Schema (matches.csv & deliveries.csv)",
        "Oracle Database 19c/21c SQL Language Reference (Analytic Functions & Views)",
        "Streamlit, Pandas, Plotly & ReportLab Official Documentation",
    ]:
        story.append(Paragraph(f"• {ref}", st["Bullet"]))

    doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    reader = PdfReader(str(out_pdf))
    page_count = len(reader.pages)
    print(f"[OK] Generated PDF Report ({page_count} pages) -> {out_pdf}")
    return out_pdf


if __name__ == "__main__":
    build_pdf_report()
