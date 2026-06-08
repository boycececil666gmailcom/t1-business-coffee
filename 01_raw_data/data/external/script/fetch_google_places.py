"""
Google Places API クライアント
==============================
Google Places API v3 (New) を使用して、当店と競合店の以下を取得:
  - 星評価 (rating)
  - レビュー数 (user_ratings_total)
  - 基本情報 (住所・緯度経度・業種・価格帯・営業時間)

使用方法:
  1. Google Cloud Console で Maps JavaScript API + Places API を有効化
  2. APIキーを api_config.env の GOOGLE_PLACES_API_KEY に設定
  3. python fetch_google_places.py

出力:
  google_places_our.csv      当社データ
  google_places_competitors.csv  競合データ
"""

import csv
import json
import time
import urllib.request
import urllib.parse
from pathlib import Path

# ── 設定 ────────────────────────────────────────────────────────
OUTPUT_DIR = Path(__file__).parent / "data"
OUTPUT_DIR.mkdir(exist_ok=True)

API_KEY = ""  # 環境変数 GOOGLE_PLACES_API_KEY から読み込む
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / "api_config.env")
    API_KEY = os.environ.get("GOOGLE_PLACES_API_KEY", "")
except ImportError:
    import os
    API_KEY = os.environ.get("GOOGLE_PLACES_API_KEY", "")

BASE_URL = "https://places.googleapis.com/v1/places:searchNearby"
DETAIL_URL = "https://places.googleapis.com/v1/places"

# ── 対象店舗定義 ────────────────────────────────────────────────
OUR_STORE = {
    "name": "cafe 砂古 本店",
    "address": "東京都中央区銀座並木通り 3-12-8",
    "lat": 35.6721,   # 銀座 並木通り おおよその緯度経度
    "lng": 139.7636,
    "radius": 50,      # 50m以内で検索
}

COMPETITORS = [
    {"name": "Starbucks 銀座通り店",      "lat": 35.6715, "lng": 139.7638, "radius": 100},
    {"name": "Starbucks 並木通り店",      "lat": 35.6720, "lng": 139.7642, "radius": 100},
    {"name": "Starbucks 花蕾通り店",      "lat": 35.6705, "lng": 139.7630, "radius": 150},
    {"name": "Doutor 並木通り本店",        "lat": 35.6723, "lng": 139.7639, "radius": 100},
    {"name": "Doutor 銀座中央通り店",      "lat": 35.6710, "lng": 139.7628, "radius": 200},
    {"name": "Blue Bottle 銀座店",        "lat": 35.6708, "lng": 139.7645, "radius": 150},
    {"name": "丸山珈琲 銀座店",            "lat": 35.6718, "lng": 139.7650, "radius": 200},
    {"name": "猿田彦珈琲 銀座本店",        "lat": 35.6700, "lng": 139.7648, "radius": 300},
    {"name": "CAFE ODR 銀座本店",          "lat": 35.6725, "lng": 139.7640, "radius": 150},
    {"name": "Eleventh  並木通り",         "lat": 35.6719, "lng": 139.7643, "radius": 100},
]


def http_get(url: str, params: dict = None) -> dict:
    """GETリクエストをsendしてdictで返す。失敗時は空dictを返す。"""
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    if API_KEY:
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}key={API_KEY}"

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:
        print(f"    HTTP Error: {e}")
        return {}


def get_place_details(place_id: str) -> dict:
    """Place IDから詳細情報を取得"""
    fields = "displayName,rating,userRatingsCount,formattedAddress,primaryType,priceLevel,regularOpeningHours,location"
    url = f"{DETAIL_URL}/{place_id}"
    params = {"fields": fields}
    return http_get(url, params)


def search_nearby(lat: float, lng: float, radius: int, keyword: str = "") -> list:
    """指定緯度経度周边の店舗を検索"""
    payload = json.dumps({
        "includedType": "cafe",
        "locationRestriction": {
            "circle": {
                "center": {"latitude": lat, "longitude": lng},
                "radius": radius,
            }
        },
        "maxResultCount": 10,
    }).encode("utf-8")

    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": API_KEY,
        "X-Goog-FieldMask": "places.id,places.displayName,places.rating,"
                             "places.userRatingsCount,places.formattedAddress,"
                             "places.primaryType,places.priceLevel,"
                             "places.regularOpeningHours,"
                             "places.location",
    }

    try:
        req = urllib.request.Request(BASE_URL, data=payload, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
            return data.get("places", [])
    except Exception as e:
        print(f"    Search Error: {e}")
        return []


def fetch_all() -> tuple:
    """
    全店舗の情報を取得して (ours_list, competitors_list) を返す。
    レートリミット: 1リクエスト/秒 (Google Places API_free)
    """
    ours = []
    comps = []

    # ── 当社を取得 ────────────────────────────────────────────
    print("[1/2] Fetching our store (Google Places API)...")
    our_places = search_nearby(
        OUR_STORE["lat"], OUR_STORE["lng"],
        OUR_STORE["radius"], OUR_STORE["name"]
    )

    for p in our_places:
        if OUR_STORE["name"] in p.get("displayName", {}).get("text", ""):
            place_id = p.get("id", "")
            # 詳細取得 (rating, reviewsがsearchでは返ってこない場合がある)
            detail = get_place_details(place_id)
            detail = detail if detail else p

            hours = detail.get("regularOpeningHours", {}).get("weekdayDescriptions", [])
            opening = "; ".join(hours) if hours else "N/A"

            ours.append({
                "store_id": "S001",
                "store_name": detail.get("displayName", {}).get("text", OUR_STORE["name"]),
                "rating": detail.get("rating") or p.get("rating"),
                "review_count": detail.get("userRatingsCount") or p.get("userRatingsCount"),
                "category": detail.get("primaryType", "cafe"),
                "address": detail.get("formattedAddress", ""),
                "opening_hours": opening,
                "price_level": detail.get("priceLevel", "N/A"),
                "latitude": detail.get("location", {}).get("latitude", OUR_STORE["lat"]),
                "longitude": detail.get("location", {}).get("longitude", OUR_STORE["lng"]),
                "place_id": place_id,
            })
            print(f"    Found: {ours[-1]['store_name']} ({ours[-1]['rating']}★, {ours[-1]['review_count']} reviews)")
            time.sleep(1)  # レートリミット
            break

    if not ours:
        print("    WARNING: Our store not found. Using fallback entry.")
        ours.append({
            "store_id": "S001",
            "store_name": OUR_STORE["name"],
            "rating": None,
            "review_count": None,
            "category": "cafe",
            "address": OUR_STORE["address"],
            "opening_hours": "N/A",
            "price_level": "N/A",
            "latitude": OUR_STORE["lat"],
            "longitude": OUR_STORE["lng"],
            "place_id": "",
        })

    # ── 競合を取得 ────────────────────────────────────────────
    print("[2/2] Fetching competitors (Google Places API)...")
    for i, comp in enumerate(COMPETITORS, 1):
        print(f"    [{i}/{len(COMPETITORS)}] {comp['name']} ...", end=" ", flush=True)
        places = search_nearby(comp["lat"], comp["lng"], comp["radius"], comp["name"])
        time.sleep(1.2)  # レートリミット

        matched = None
        for p in places:
            if comp["name"] in p.get("displayName", {}).get("text", ""):
                place_id = p.get("id", "")
                detail = get_place_details(place_id)
                detail = detail if detail else p

                hours = detail.get("regularOpeningHours", {}).get("weekdayDescriptions", [])
                opening = "; ".join(hours) if hours else "N/A"

                matched = {
                    "competitor_id": f"COMP{i:03d}",
                    "name": detail.get("displayName", {}).get("text", comp["name"]),
                    "rating": detail.get("rating") or p.get("rating"),
                    "review_count": detail.get("userRatingsCount") or p.get("userRatingsCount"),
                    "category": detail.get("primaryType", "cafe"),
                    "address": detail.get("formattedAddress", ""),
                    "opening_hours": opening,
                    "price_level": detail.get("priceLevel", "N/A"),
                    "latitude": detail.get("location", {}).get("latitude", comp["lat"]),
                    "longitude": detail.get("location", {}).get("longitude", comp["lng"]),
                    "distance_m": None,  # Popular Timesで別途計算
                    "place_id": place_id,
                }
                break

        if matched:
            print(f"OK ({matched['rating']}★, {matched['review_count']} reviews)")
        else:
            print("Not found — adding fallback")
            comps.append({
                "competitor_id": f"COMP{i:03d}",
                "name": comp["name"],
                "rating": None,
                "review_count": None,
                "category": "cafe",
                "address": "",
                "opening_hours": "N/A",
                "price_level": "N/A",
                "latitude": comp["lat"],
                "longitude": comp["lng"],
                "distance_m": None,
                "place_id": "",
            })
            time.sleep(1)
            continue

        comps.append(matched)

    return ours, comps


def write_csvs(ours: list, comps: list):
    """resultsをCSVに書き込み"""
    # 当社
    if ours:
        with open(OUTPUT_DIR / "google_places_our.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=ours[0].keys())
            writer.writeheader()
            writer.writerows(ours)
        print(f"  Wrote: google_places_our.csv ({len(ours)} record)")

    # 競合
    if comps:
        with open(OUTPUT_DIR / "google_places_competitors.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=comps[0].keys())
            writer.writeheader()
            writer.writerows(comps)
        print(f"  Wrote: google_places_competitors.csv ({len(comps)} records)")


if __name__ == "__main__":
    import os

    if not API_KEY or API_KEY == "your_google_places_api_key_here":
        print("ERROR: GOOGLE_PLACES_API_KEY not set.")
        print("  1. Open https://console.cloud.google.com/")
        print("  2. Create a project and enable 'Places API (New)'")
        print("  3. Get an API key and add it to api_config.env")
        print("  4. Re-run this script")
        exit(1)

    print("\n=== Google Places API データ取得 ===\n")
    ours, comps = fetch_all()
    write_csvs(ours, comps)
    print("\nDone.")
