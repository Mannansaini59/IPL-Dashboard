"""
03_load_sql.py
--------------
Creates the SQLite star-schema database from `sql/schema.sql`, loads all cleaned
star-schema CSVs from `data/clean/`, executes every analytical query in
`sql/queries.sql`, and exports each result to `reports/sql_outputs/query_<n>.csv`.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = ROOT_DIR / "data" / "clean"
SQL_DIR = ROOT_DIR / "sql"
DB_PATH = ROOT_DIR / "data" / "ipl_analytics.db"
OUT_DIR = ROOT_DIR / "reports" / "sql_outputs"


def split_sql_statements(sql_text: str) -> list[str]:
    """Split SQL file into executable statements ignoring comment-only blocks."""
    lines = []
    for line in sql_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("--"):
            continue
        lines.append(line)
    cleaned = "\n".join(lines)
    return [stmt.strip() for stmt in cleaned.split(";") if stmt.strip()]


def load_and_run_sql() -> list[Path]:
    """Create SQLite DB, load CSVs, run analytical queries, and export CSV results."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    schema_sql = (SQL_DIR / "schema.sql").read_text(encoding="utf-8")
    queries_sql = (SQL_DIR / "queries.sql").read_text(encoding="utf-8")

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(schema_sql)

        table_load_order = [
            "dim_season",
            "dim_team",
            "dim_player",
            "dim_match",
            "fact_deliveries",
        ]
        for table in table_load_order:
            csv_path = CLEAN_DIR / f"{table}.csv"
            if table == "dim_player":
                df = pd.read_csv(csv_path, keep_default_na=False)
            else:
                df = pd.read_csv(csv_path, na_values=[""], keep_default_na=False)
            # Keep nullable integer foreign keys as Int64 -> None in SQLite
            for fk_col in ["winner_id", "player_dismissed_id"]:
                if fk_col in df.columns:
                    df[fk_col] = pd.to_numeric(df[fk_col], errors="coerce").astype("Int64")
            df.to_sql(table, conn, if_exists="append", index=False)
            print(f"[SQL LOAD] {table}: {len(df)} rows inserted")

        conn.commit()

        statements = split_sql_statements(queries_sql)
        saved_paths: list[Path] = []
        for idx, stmt in enumerate(statements, start=1):
            res_df = pd.read_sql_query(stmt, conn)
            out_path = OUT_DIR / f"query_{idx}.csv"
            res_df.to_csv(out_path, index=False)
            saved_paths.append(out_path)
            print(f"[SQL QUERY {idx}] {len(res_df)} rows -> {out_path.name}")
        return saved_paths
    finally:
        conn.close()


if __name__ == "__main__":
    load_and_run_sql()
