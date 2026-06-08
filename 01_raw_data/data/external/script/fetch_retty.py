"""
Retty API/Scraper
=================
Rettyの店铺页面から评级・推荐データを取得します。

Rettyは公式APIを提供していないため、Webスクレイピングを使用します。
食べログと同様の注意: robots.txt確認・レートリミット（3秒間隔）遵守。

使用方法:
  1. pip install requests beautifulsoup4 lxml
  2. python fetch_retty.py

出力:
  retty_rating.csv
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

# ── 対象店舗 (Retty店铺URL) ────────────────────────────────────
# Retty URL例: https://retty.me/restaurant/show/12345678/
# ※実際のURLは各自で確認·設定してください
OUR_STORE = {
    "name": "cafe 砂古 本店",
    "retty_url": "https://retty.me/restaurant/show/12345678/",  # 仮URL
    "lat": 35.6721,
    "lng": 139.7636,
}

COMPETITORS = [
    {"name": "Starbucks 銀座通り店",   "retty_url": "https://retty.me/restaurant/show/11111111/", "lat": 35.6715, "lng": 139.7638},
    {"name": "Starbucks 並木通り店",   "retty_url": "https://retty.me/restaurant/show/22222222/", "lat": 35.6720, "lng": 139.7642},
    {"name": "Starbucks 花蕾通り店",   "retty_url": "https://retty.me/restaurant/show/33333333/", "lat": 35.6705, "lng": 139.7630},
    {"name": "Doutor 並木通り本店",    "retty_url": "https://retty.me/restaurant/show/44444444/", "lat": 35.6723, "lng": 139.7639},
    {"name": "Doutor 銀座中央通り店",  "retty_url": "https://retty.me/restaurant/show/55555555/", "lat": 35.6710, "lng": 139.7628},
    {"name": "Blue Bottle 銀座店",     "retty_url": "https://retty.me/restaurant/show/66666666/", "lat": 35.6708, "lng": 139.7645},
    {"name": "丸山珈琲 銀座店",         "retty_url": "https://retty.me/restaurant/show/77777777/", "lat": 35.6718, "lng": 139.7650},
    {"name": "猿田彦珈琲 銀座本店",     "retty_url": "https://retty.me/restaurant/show/88888888/", "lat": 35.6700, "lng": 139.7648},
    {"name": "CAFE ODR 銀座本店",       "retty_url": "https://retty.me/restaurant/show/99999999/", "lat": 35.6725, "lng": 139.7640},
    {"name": "Eleventh  並木通り",      "retty_url": "https://retty.me/restaurant/show/10101010/", "lat": 35.6719, "lng": 139.7643},
]


def parse_retty_page(html: str, entity_name: str) -> dict:
    """
    Retty HTML页面から評価·推荐データを抽出。
    返すdict: rating, total_recommendations, 5/4/3/2/1星の数, recommendation_rate
    """
    soup = BeautifulSoup(html, "lxml")
    result = {
        "entity": entity_name,
        "rating": None,
        "total_recommendations": None,
        "five_star": None,
        "four_star": None,
        "three_star": None,
        "two_star": None,
        "one_star": None,
        "recommendation_rate": None,
        "note": "",
    }

    try:
        # Rettyの评级 (星级 JS变量から抽出)
        scripts = soup.find_all("script")
        for script in scripts:
            text = script.string or ""
            if "rating" in text.lower():
                try:
                    # JSON风の抽出
                    import re
                    m = re.search(r'"rating"\s*:\s*([0-9.]+)', text)
                    if m:
                        result["rating"] = float(m.group(1))
                    m2 = re.search(r'"totalCount"\s*:\s*(\d+)', text)
                    if m2:
                        result["total_recommendations"] = int(m2.group(1))
                except Exception:
                    pass

        # HTMLからの直接抽出
        rating_elem = soup.select_one('[class*="rating"], [class*="score"]')
        if rating_elem:
            try:
                txt = rating_elem.get_text(strip=True)
                result["rating"] = float(txt)
            except ValueError:
                pass

        # 推荐数
        count_elem = soup.select_one('[class*="count"], [class*="recommend"]')
        if count_elem:
            try:
                txt = count_elem.get_text(strip=True).replace(",", "")
                result["total_recommendations"] = int(txt)
            except ValueError:
                pass

    except Exception as e:
        result["note"] = f"Parse error: {e}"

    return result


def fetch_retty_page(url: str, session) -> str:
    """Retty店铺页面を取得"""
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
    """全店舗のRettyデータを取得"""
    results = []

    print("[1/11] Fetching our store (Retty)...")
    with requests.Session() as session:
        html = fetch_retty_page(OUR_STORE["retty_url"], session)
        if html:
            r = parse_retty_page(html, OUR_STORE["name"])
            r["entity_type"] = "ours"
            r["store_id"] = "S001"
            r["competitor_id"] = ""
            r["source"] = "Retty"
            r["lat"] = OUR_STORE["lat"]
            r["lng"] = OUR_STORE["lng"]
            print(f"    OK: {r['rating']}★, {r['total_recommendations']} recs")
            results.append(r)
        else:
            print("    Failed to fetch")
            results.append({
                "entity": OUR_STORE["name"], "entity_type": "ours",
                "store_id": "S001", "competitor_id": "",
                "rating": None, "total_recommendations": None,
                "five_star": None, "four_star": None, "three_star": None,
                "two_star": None, "one_star": None, "recommendation_rate": None,
                "source": "Retty", "note": "Fetch failed", "lat": OUR_STORE["lat"], "lng": OUR_STORE["lng"],
            })
        time.sleep(3)

        for i, comp in enumerate(COMPETITORS, 1):
            print(f"    [{i}/{len(COMPETITORS)}] {comp['name']} ...", end=" ", flush=True)
            html = fetch_retty_page(comp["retty_url"], session)
            time.sleep(random.uniform(2.5, 4.5))

            if html:
                r = parse_retty_page(html, comp["name"])
                r["entity_type"] = "competitor"
                r["store_id"] = ""
                r["competitor_id"] = f"COMP{i:03d}"
                r["source"] = "Retty"
                r["lat"] = comp["lat"]
                r["lng"] = comp["lng"]
                print(f"OK: {r['rating']}★, {r['total_recommendations']} recs")
                results.append(r)
            else:
                print("Failed")
                results.append({
                    "entity": comp["name"], "entity_type": "competitor",
                    "store_id": "", "competitor_id": f"COMP{i:03d}",
                    "rating": None, "total_recommendations": None,
                    "five_star": None, "four_star": None, "three_star": None,
                    "two_star": None, "one_star": None, "recommendation_rate": None,
                    "source": "Retty", "note": "Fetch failed",
                    "lat": comp["lat"], "lng": comp["lng"],
                })

    return results


def write_csv(results: list):
    if not results:
        return
    fieldnames = [
        "entity", "entity_type", "store_id", "competitor_id", "source",
        "rating", "total_recommendations",
        "five_star", "four_star", "three_star", "two_star", "one_star",
        "recommendation_rate", "note", "lat", "lng",
    ]
    with open(OUTPUT_DIR / "retty_rating.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(results)
    print(f"\nWrote: retty_rating.csv ({len(results)} records)")


if __name__ == "__main__":
    if not HAS_DEPS:
        print("ERROR: Required packages not installed.")
        print("  pip install requests beautifulsoup4 lxml")
        exit(1)

    print("\n=== Retty スクレイピング ===")
    print("WARNING: Rettyのスクレイピングは利用規約违反となる可能性があります。")
    print("         各自の判断で使用してください。\n")

    results = fetch_all()
    write_csv(results)
    print("\nDone.")
