"""
SQLクエリ実行 & 結果保存 — run_queries.py
==========================================
02_analytics.sql の全クエリを実行し、結果をCSVで `output/` フォルダに保存する。

クエリの定義は 02_analytics.sql 内で `META: prefix=xx|description=yy` のコメントとして
管理されており、本スクリプトはそれを動的にパースして実行する。

使用方法:
  cd 03_query_and_analyze
  python run_queries.py

出力先:
  03_query_and_analyze/output/
    01_monthly_financials.csv
    02_annual_financial_summary.csv
    03_cost_structure.csv
    ... (全21クエリ)
"""

import csv
import re
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent / "02_transform_and_build"
DB_PATH  = BASE_DIR / "coffee_ma.db"
OUT_DIR  = Path(__file__).parent / "output"
SQL_FILE = Path(__file__).parent / "02_analytics.sql"
OUT_DIR.mkdir(exist_ok=True)


def parse_queries(sql_path: Path) -> list:
    """02_analytics.sql をパースし、(prefix, sql, description) のリストを返す。"""
    content = sql_path.read_text(encoding="utf-8")
    entries = []
    for chunk in re.split(r"(?=^\s*--\s*META:)", content, flags=re.MULTILINE):
        chunk = chunk.strip()
        if not chunk:
            continue
        meta = re.search(r"META:\s*prefix=([^|]+)\|description=(.+)", chunk)
        if not meta:
            continue
        prefix = meta.group(1).strip()
        desc   = meta.group(2).strip()
        sql    = chunk[meta.end():].strip()
        entries.append((prefix, sql, desc))
    return entries


QUERIES = parse_queries(SQL_FILE)


def run_query(conn, sql: str) -> list:
    cur = conn.cursor()
    cur.execute(sql)
    if not cur.description:
        return []
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row)) for row in cur.fetchall()]


def write_csv(path: Path, rows: list):
    if not rows:
        path.write_text("(no data)", encoding="utf-8")
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def main():
    if not DB_PATH.exists():
        print(f"ERROR: DB not found at {DB_PATH}")
        print("  Run build_db.py first:")
        print(f"    cd {BASE_DIR.name} && python build_db.py")
        return

    conn = sqlite3.connect(str(DB_PATH))
    print(f"\nDB: {DB_PATH}")
    print(f"Output: {OUT_DIR}\n")

    total = len(QUERIES)
    for i, (prefix, sql, desc) in enumerate(QUERIES, 1):
        out_path = OUT_DIR / f"{prefix}.csv"
        print(f"  [{i:02d}/{total}] {prefix}.csv  —  {desc}")
        try:
            rows = run_query(conn, sql)
            write_csv(out_path, rows)
            print(f"           -> {len(rows)} rows")
        except Exception as e:
            print(f"           -> ERROR: {e}")
            out_path.write_text(f"ERROR: {e}", encoding="utf-8")

    conn.close()

    print(f"\n{'='*60}")
    print(f"  Done. {total} query results saved to:")
    print(f"  {OUT_DIR}")
    total_size = sum(f.stat().st_size for f in OUT_DIR.glob("*.csv"))
    print(f"  Total: {total_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
