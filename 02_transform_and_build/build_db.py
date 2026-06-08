"""
Step 2: Transform & Build — build_db.py
=========================================
Purpose: Transform raw CSV data into a SQLite DWH with internal/external tables.

─────────────────────────────────────────────────────────────
【テーブル構成 — 内部データ / 外部データ】
─────────────────────────────────────────────────────────────

INTERNAL DATA:
  store.csv               → int_store        (店舗マスタ: 1店舗)
  financials.csv           → int_financials   (月次P&L: 36ヶ月)
  balance_sheet.csv        → int_balance_sheet(年次貸借対照表: 3期)
  certifications.csv       → int_certifications(焙煎・咖啡认定资格: 8件)
  customers.csv            → int_customers     (顧客マスタ: 1,200名)
  employees.csv            → int_employees    (従業員マスタ: 20名)

EXTERNAL DATA:
  google_maps_reviews.csv     → ext_google_maps    (Google Mapsレビュー: ~3,567件)
  google_popular_times.csv     → ext_popular_times (Popular Times: ~176件)
  tabelog_rating.csv          → ext_tabelog       (食べログ評価: 11件)
  retty_rating.csv            → ext_retty         (Retty評価: 11件)
  instagram_metrics.csv        → ext_instagram     (Instagram: 11件)
  competitor_external.csv      → ext_competitors   (競合横断比較: 11件)
  sns_monthly.csv             → ext_sns_monthly   (SNS月次メトリクス: 36件)

─────────────────────────────────────────────────────────────
【ANALYTICAL VIEWS】
─────────────────────────────────────────────────────────────
  v_monthly_financials       月次P&Lトレンド (成長率・利益率)
  v_financial_summary         年度別財務サマリー
  v_balance_sheet_trend       貸借対照表3期比較
  v_certification_summary     认定资格サマリー
  v_customer_segment          顧客分层LTV分析
  v_google_competitor_avg    Google Maps: 当社 vs 競合平均
  v_platform_rating_summary   SNS平台别 rating 横並び
  v_traffic_comparison       Popular Times: 当社 vs 競合

出力: coffee_ma.db
Schema source: 01_schema.sql (single source of truth — do NOT edit SQL inline here)
"""

import csv
from pathlib import Path
import sqlite3

DATA_DIR    = Path(__file__).parent.parent / "01_raw_data" / "data"
SCHEMA_PATH = Path(__file__).parent / "01_schema.sql"
DB_PATH     = Path(__file__).parent / "coffee_ma.db"


# ─────────────────────────────────────────────────────────────
# CSVテーブル定義: (subdir, csv_filename, primary_key)
# ─────────────────────────────────────────────────────────────
CSV_TABLES = {
    # INTERNAL
    "int_store":           ("internal",  "store.csv",               "store_id"),
    "int_financials":      ("internal",  "financials.csv",             None),
    "int_balance_sheet":   ("internal",  "balance_sheet.csv",           None),
    "int_certifications":  ("internal",  "certifications.csv",          "cert_id"),
    "int_customers":       ("internal",  "customers.csv",             "customer_id"),
    "int_employees":       ("internal",  "employees.csv",             "employee_id"),
    # EXTERNAL
    "ext_google_maps":     ("external",  "google_maps_reviews.csv",     "review_id"),
    "ext_popular_times":   ("external",  "google_popular_times.csv",    None),
    "ext_tabelog":        ("external",  "tabelog_rating.csv",          None),
    "ext_retty":          ("external",  "retty_rating.csv",            None),
    "ext_instagram":       ("external",  "instagram_metrics.csv",        None),
    "ext_competitors":      ("external",  "competitor_external.csv",     None),
    "ext_sns_monthly":     ("external",  "sns_monthly.csv",             None),
}


def build_schema(conn):
    """Read and execute SQL from 01_schema.sql (single source of truth)."""
    raw = SCHEMA_PATH.read_text(encoding="utf-8")
    for stmt in _split_sql(raw):
        if stmt.strip():
            conn.executescript(stmt)


def _split_sql(text: str) -> list:
    """Split a SQL file (comments stripped, one statement per entry)."""
    result, buf = [], []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("--"):
            continue
        buf.append(line)
        if stripped.endswith(";"):
            result.append("\n".join(buf))
            buf = []
    if buf:
        joined = "\n".join(buf).strip()
        if joined:
            result.append(joined)
    return result


def load_csv(conn, table, subdir, csv_file):
    path = DATA_DIR / subdir / csv_file
    print(f"  [{subdir}] {csv_file} -> {table} ...", end=" ", flush=True)
    with open(path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames
        cur = conn.cursor()

        if table == "int_financials" and "year" not in cols:
            cols = cols + ["year"]
            for row in reader:
                row["year"] = int(row["month"][:4])
                cur.execute(f"INSERT OR IGNORE INTO {table} ({', '.join(cols)}) VALUES ({', '.join(['?'] * len(cols))})",
                            [row[c] for c in cols])
        else:
            placeholders = ", ".join(["?"] * len(cols))
            sql = f"INSERT OR IGNORE INTO {table} ({', '.join(cols)}) VALUES ({placeholders})"
            for row in reader:
                cur.execute(sql, [row.get(c, "") for c in cols])
    print(f"OK ({cur.rowcount:,} rows)")


def main():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=OFF")
    conn.execute("PRAGMA cache_size=200000")

    print("\nBuilding schema...")
    build_schema(conn)

    print("\nLoading CSV files...")
    for table, (subdir, csv_file, _) in CSV_TABLES.items():
        load_csv(conn, table, subdir, csv_file)

    conn.commit()
    conn.execute("ANALYZE")
    conn.commit()

    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM int_financials")
    fin = cur.fetchone()[0] or 0
    cur.execute("SELECT COUNT(*) FROM int_customers")
    cust = cur.fetchone()[0] or 0
    cur.execute("SELECT COUNT(*) FROM ext_google_maps")
    gmap = cur.fetchone()[0] or 0
    cur.execute("SELECT COUNT(*) FROM ext_competitors")
    comp = cur.fetchone()[0] or 0

    print(f"\nDB build complete: {DB_PATH}")
    print(f"  Internal: financials={fin}, customers={cust}, certifications=8")
    print(f"  External: google_reviews={gmap:,}, competitors={comp}")
    print(f"  DB size: {DB_PATH.stat().st_size / (1024*1024):.1f} MB")

    conn.close()


if __name__ == "__main__":
    main()
