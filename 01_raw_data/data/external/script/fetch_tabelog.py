"""
食べログ (Tabelog) Scraper
===========================
食べログ网页をスクレイプして、評価・レビュー情報を取得します。

注意事項:
  - 食べログは公式APIを提供していないため、Webスクレイピングを使用します。
  - robots.txtを確認し、1秒以上のリクエスト間隔を確保してください。
  - 過剰な負荷かけは禁止されています。
  - スクリーンレイピングは食べログの利用規約违反となる可能性があります。
    必ず各自で規約を確認してください。

使用方法:
  1. pip install requests beautifulsoup4 lxml
  2. python fetch_tabelog.py

出力:
  tabelog_ratings.csv
"""

import csv
import json
import random
import time
import urllib.request
import urllib.parse
from pathlib import Path

try:
    import requests
    from bs4 import BeautifulSoup
    HAS_DEPS = True
except ImportError:
    HAS_DEPS = False

# ── 設定 ────────────────────────────────────────────────────────
OUTPUT_DIR = Path(__file__).parent / "data"
OUTPUT_DIR.mkdir(exist_ok=True)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)

HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept-Language": "ja-JP,ja;q=0.9,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Referer": "https://www.google.com/",
}

# ── 対象店舗 (食べログ店铺URL) ──────────────────────────────────
# 食べログ店铺URLは shop_id だけでアクセス可能
# 例: https://tabelog.com/tokyo/A1302/A130201/13002178/
# ※実際のURLは各自で確認·設定してください
OUR_STORE = {
    "name": "cafe 砂古 本店",
    "tabelog_url": "https://tabelog.com/tokyo/A1302/A130201/13002178/",  # 仮URL
    "lat": 35.6721,
    "lng": 139.7636,
}

COMPETITORS = [
    {"name": "Starbucks 銀座通り店",   "tabelog_url": "https://tabelog.com/tokyo/A1302/A130201/13001111/", "lat": 35.6715, "lng": 139.7638},
    {"name": "Starbucks 並木通り店",   "tabelog_url": "https://tabelog.com/tokyo/A1302/A130201/13002222/", "lat": 35.6720, "lng": 139.7642},
    {"name": "Starbucks 花蕾通り店",   "tabelog_url": "https://tabelog.com/tokyo/A1302/A130201/13003333/", "lat": 35.6705, "lng": 139.7630},
    {"name": "Doutor 並木通り本店",    "tabelog_url": "https://tabelog.com/tokyo/A1302/A130201/13004444/", "lat": 35.6723, "lng": 139.7639},
    {"name": "Doutor 銀座中央通り店",  "tabelog_url": "https://tabelog.com/tokyo/A1302/A130201/13005555/", "lat": 35.6710, "lng": 139.7628},
    {"name": "Blue Bottle 銀座店",     "tabelog_url": "https://tabelog.com/tokyo/A1302/A130201/13006666/", "lat": 35.6708, "lng": 139.7645},
    {"name": "丸山珈琲 銀座店",         "tabelog_url": "https://tabelog.com/tokyo/A1302/A130201/13007777/", "lat": 35.6718, "lng": 139.7650},
    {"name": "猿田彦珈琲 銀座本店",     "tabelog_url": "https://tabelog.com/tokyo/A1302/A130201/13008888/", "lat": 35.6700, "lng": 139.7648},
    {"name": "CAFE ODR 銀座本店",       "tabelog_url": "https://tabelog.com/tokyo/A1302/A130201/13009999/", "lat": 35.6725, "lng": 139.7640},
    {"name": "Eleventh  並木通り",      "tabelog_url": "https://tabelog.com/tokyo/A1302/A130201/13001010/", "lat": 35.6719, "lng": 139.7643},
]


def parse_tabelog_page(html: str, entity_name: str) -> dict:
    """
    食べログHTML页面から評価情報を抽出。
    返すdict: rating, review_count, 早起き_score, 份量_score, CP_score, drive_score, rank_percentile
    """
    soup = BeautifulSoup(html, "lxml")
    result = {
        "entity": entity_name,
        "rating": None,
        "review_count": None,
        "rank_percentile": None,
        "早起き_score": None,
        "份量_score": None,
        "CP_score": None,
        "drive_score": None,
        "dinner_budget": None,
        "lunch_budget": None,
        "note": "",
    }

    try:
        # 食べログの点数 (3.5形式)
        rating_elem = soup.select_one(".rdheader-rating__score-val")
        if rating_elem:
            result["rating"] = float(rating_elem.get_text(strip=True))

        # レビュー数
        review_elem = soup.select_one(".rdheader-review-count__target")
        if review_elem:
            txt = review_elem.get_text(strip=True).replace("件", "").replace(",", "")
            result["review_count"] = int(txt) if txt.isdigit() else None

        # ランキングパーセンタイル
        rank_elem = soup.select_one(".rdheader-ranking__rd-user-count-num")
        if rank_elem:
            txt = rank_elem.get_text(strip=True).replace("%", "").replace(",", "")
            result["rank_percentile"] = int(txt) if txt.lstrip("-0123456789") == "" else None

        # 個別スコア (朝·昼·CP·交通)
        score_map = {"朝 ": "早起き_score", "昼": "份量_score",
                     "CP": "CP_score", "交通": "drive_score"}
        for elem in soup.select(".rating-tree__node-val"):
            label = elem.get("data-label", "")
            for k, v in score_map.items():
                if k in label:
                    try:
                        result[v] = float(elem.get_text(strip=True))
                    except ValueError:
                        pass

        # 予算
        budgets = soup.select(".rdheader-budget__price")
        if budgets and len(budgets) >= 1:
            try:
                result["lunch_budget"] = int(budgets[0].get_text(strip=True).replace("~", "").replace("円", "").replace(",", ""))
            except ValueError:
                pass

    except Exception as e:
        result["note"] = f"Parse error: {e}"

    return result


def fetch_tabelog_page(url: str, session) -> str:
    """requests sessionで食べログ页面を取得"""
    try:
        resp = session.get(url, headers=HEADERS, timeout=15)
        if resp.status_code == 200:
            return resp.text
        else:
            print(f"    HTTP {resp.status_code}")
            return ""
    except Exception as e:
        print(f"    Request error: {e}")
        return ""


def fetch_all() -> list:
    """全店舗の食べログデータを取得"""
    results = []

    # 当社
    print("[1/11] Fetching our store (Tabelog)...")
    with requests.Session() as session:
        # 当社は1回で取得
        html = fetch_tabelog_page(OUR_STORE["tabelog_url"], session)
        if html:
            r = parse_tabelog_page(html, OUR_STORE["name"])
            r["entity_type"] = "ours"
            r["store_id"] = "S001"
            r["competitor_id"] = ""
            r["source"] = "食べログ"
            r["lat"] = OUR_STORE["lat"]
            r["lng"] = OUR_STORE["lng"]
            print(f"    OK: {r['rating']}点, {r['review_count']} reviews")
            results.append(r)
        else:
            print("    Failed to fetch")
            results.append({
                "entity": OUR_STORE["name"], "entity_type": "ours",
                "store_id": "S001", "competitor_id": "",
                "rating": None, "review_count": None, "rank_percentile": None,
                "早起き_score": None, "份量_score": None, "CP_score": None, "drive_score": None,
                "dinner_budget": None, "lunch_budget": None,
                "source": "食べログ", "note": "Fetch failed", "lat": OUR_STORE["lat"], "lng": OUR_STORE["lng"],
            })
        time.sleep(3)  # レートリミット

        # 競合
        for i, comp in enumerate(COMPETITORS, 1):
            print(f"    [{i}/{len(COMPETITORS)}] {comp['name']} ...", end=" ", flush=True)
            html = fetch_tabelog_page(comp["tabelog_url"], session)
            time.sleep(random.uniform(2.0, 4.0))  # 2~4秒間隔

            if html:
                r = parse_tabelog_page(html, comp["name"])
                r["entity_type"] = "competitor"
                r["store_id"] = ""
                r["competitor_id"] = f"COMP{i:03d}"
                r["source"] = "食べログ"
                r["lat"] = comp["lat"]
                r["lng"] = comp["lng"]
                print(f"OK: {r['rating']}点, {r['review_count']} reviews")
                results.append(r)
            else:
                print("Failed")
                results.append({
                    "entity": comp["name"], "entity_type": "competitor",
                    "store_id": "", "competitor_id": f"COMP{i:03d}",
                    "rating": None, "review_count": None, "rank_percentile": None,
                    "早起き_score": None, "份量_score": None, "CP_score": None, "drive_score": None,
                    "dinner_budget": None, "lunch_budget": None,
                    "source": "食べログ", "note": "Fetch failed", "lat": comp["lat"], "lng": comp["lng"],
                })

    return results


def write_csv(results: list):
    if not results:
        return
    fieldnames = [
        "entity", "entity_type", "store_id", "competitor_id", "source",
        "rating", "review_count", "rank_percentile",
        "早起き_score", "份量_score", "CP_score", "drive_score",
        "dinner_budget", "lunch_budget", "note", "lat", "lng",
    ]
    with open(OUTPUT_DIR / "tabelog_rating.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(results)
    print(f"\nWrote: tabelog_rating.csv ({len(results)} records)")


if __name__ == "__main__":
    if not HAS_DEPS:
        print("ERROR: Required packages not installed.")
        print("  pip install requests beautifulsoup4 lxml")
        exit(1)

    print("\n=== 食べログ (Tabelog) スクレイピング ===")
    print("WARNING: 食べログのスクレイピングは利用規約违反となる可能性があります。")
    print("         各自の判断で使用してください。\n")

    results = fetch_all()
    write_csv(results)
    print("\nDone.")
