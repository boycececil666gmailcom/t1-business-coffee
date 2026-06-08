"""
Instagram Graph API クライアント
================================
Meta for Developers の Instagram Graph API を使用して、
当店のInstagramビジネスアカウントから以下を取得:
  - フォロワー数 (followers_count)
  - メディア数 (media_count)
  - 平均いいね数・コメント数 (engagement metrics)
  - Reels平均再生数 (if available)

前提条件:
  1. Meta for Developers でAppを作成し、"Instagram Graph API"を追加
  2. App Typeを"Business"に設定
  3. InstagramビジネスアカウントをFacebookページに接続
  4. User Access Tokenを取得（Graph API Explorerで許可を得る）
  5. api_config.env に設定写入

使用方法:
  1. pip install requests
  2. python fetch_instagram.py

出力:
  instagram_metrics.csv
"""

import csv
import json
import time
import urllib.request
import urllib.parse
from pathlib import Path
from datetime import datetime, timedelta

# ── 設定 ────────────────────────────────────────────────────────
OUTPUT_DIR = Path(__file__).parent / "data"
OUTPUT_DIR.mkdir(exist_ok=True)

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / "api_config.env")
    import os
    APP_ID     = os.environ.get("INSTAGRAM_APP_ID", "")
    APP_SECRET = os.environ.get("INSTAGRAM_APP_SECRET", "")
    ACCESS_TOKEN = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "")
    IG_USER_ID = os.environ.get("INSTAGRAM_BUSINESS_ACCOUNT_ID", "")
except ImportError:
    import os
    APP_ID     = os.environ.get("INSTAGRAM_APP_ID", "")
    APP_SECRET = os.environ.get("INSTAGRAM_APP_SECRET", "")
    ACCESS_TOKEN = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "")
    IG_USER_ID = os.environ.get("INSTAGRAM_BUSINESS_ACCOUNT_ID", "")

GRAPH_BASE = "https://graph.facebook.com/v19.0"

# ── 対象アカウント ──────────────────────────────────────────────
# InstagramビジネスアカウントのID
OUR_ACCOUNT = {
    "username": "cafe_sako_ginza",  # 実際のインスタユーザーネーム
    "ig_user_id": IG_USER_ID,       # Graph API用IGユーザーID
    "name": "cafe 砂古 本店",
    "lat": 35.6721,
    "lng": 139.7636,
}

COMPETITOR_USERNAMES = [
    "starbucks_japan",
    "doutor_coffee_official",
    "bluebottlejapan",
    "maruyamacoffee",
    "saru_tahika_coffee",
    "cafe_odr",
    "eleventhcoffee",
]


def api_get(endpoint: str, params: dict = None) -> dict:
    """Graph APIにGETリクエスト"""
    url = f"{GRAPH_BASE}/{endpoint}"
    params = params or {}
    params["access_token"] = ACCESS_TOKEN
    url += "?" + urllib.parse.urlencode(params)

    try:
        with urllib.request.urlopen(url, timeout=20) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:
        print(f"    API Error: {e}")
        try:
            err_body = json.loads(e.read().decode()) if hasattr(e, "read") else {}
            print(f"    Detail: {err_body}")
        except Exception:
            pass
        return {}


def get_basic_profile(ig_user_id: str) -> dict:
    """基本プロフィール取得"""
    fields = "id,username,name,followers_count,follows_count,media_count,biography"
    return api_get(ig_user_id, {"fields": fields})


def get_media_list(ig_user_id: str, limit: int = 30) -> list:
    """直近N件の投稿リスト取得"""
    endpoint = f"{ig_user_id}/media"
    params = {
        "fields": "id,timestamp,media_type,permalink,like_count,comments_count,"
                  "caption,reach,saved,video_view_count",
        "limit": limit,
    }
    data = api_get(endpoint, params)
    return data.get("data", [])


def calculate_engagement(followers: int, media_list: list) -> dict:
    """エンゲージメント指標を計算"""
    if not media_list:
        return {
            "avg_likes": 0, "avg_comments": 0,
            "avg_reach": 0, "avg_saved": 0,
            "engagement_rate": 0,
        }

    total_likes = sum(m.get("like_count", 0) or 0 for m in media_list)
    total_comments = sum(m.get("comments_count", 0) or 0 for m in media_list)
    total_reach = sum(m.get("reach", 0) or 0 for m in media_list)
    total_saved = sum(m.get("saved", 0) or 0 for m in media_list)
    n = len(media_list)

    avg_likes = total_likes / n
    avg_comments = total_comments / n
    avg_reach = total_reach / n
    avg_saved = total_saved / n

    # エンゲージメント率 = (いいね+コメント) / フォロワー数 × 100
    eng_rate = ((total_likes + total_comments) / n / followers * 100) if followers > 0 else 0

    return {
        "avg_likes": round(avg_likes, 1),
        "avg_comments": round(avg_comments, 1),
        "avg_reach": round(avg_reach, 1),
        "avg_saved": round(avg_saved, 1),
        "engagement_rate": round(eng_rate, 2),
    }


def get_hashtag_reach(ig_user_id: str) -> dict:
    """直近投稿上位5件の合計リーチを計算"""
    media = get_media_list(ig_user_id, limit=5)
    total_reach = sum(m.get("reach", 0) or 0 for m in media)
    return {"hashtag_reach": total_reach, "top_posts_count": len(media)}


def fetch_account(username: str, ig_user_id: str, name: str, is_ours: bool) -> dict:
    """单个アカウントのデータを取得してdictで返す"""
    result = {
        "entity": name,
        "entity_type": "ours" if is_ours else "competitor",
        "store_id": "S001" if is_ours else "",
        "competitor_id": "" if is_ours else username,
        "source": "Instagram Graph API",
        "username": username,
        "ig_user_id": ig_user_id,
        "followers": 0, "following": 0, "posts": 0,
        "avg_likes": 0, "avg_comments": 0,
        "engagement_rate": 0, "avg_reach": 0, "avg_saved": 0,
        "hashtag_reach": 0, "stories_per_week": 0,
        "reels_avg_views": 0,
        "top_hashtags": "",
        "note": "",
        "lat": OUR_ACCOUNT["lat"] if is_ours else 0,
        "lng": OUR_ACCOUNT["lng"] if is_ours else 0,
    }

    if not ig_user_id or ig_user_id == "your_instagram_business_account_id_here":
        result["note"] = "IG_USER_ID not configured"
        return result

    profile = get_basic_profile(ig_user_id)
    if "error" in profile:
        result["note"] = f"API Error: {profile.get('error', {}).get('message', str(profile))}"
        return result

    followers = profile.get("followers_count", 0)
    following = profile.get("follows_count", 0)
    media_count = profile.get("media_count", 0)

    media = get_media_list(ig_user_id, limit=30)
    eng = calculate_engagement(followers, media)
    hashtag_data = get_hashtag_reach(ig_user_id)

    result.update({
        "followers": followers,
        "following": following,
        "posts": media_count,
        **eng,
        **hashtag_data,
    })

    return result


def fetch_all() -> list:
    """全アカウントのInstagramデータを取得"""
    results = []

    print("[Instagram Graph API] Fetching our account...")
    ours = fetch_account(
        OUR_ACCOUNT["username"],
        OUR_ACCOUNT["ig_user_id"],
        OUR_ACCOUNT["name"],
        is_ours=True,
    )
    print(f"    Followers: {ours['followers']:,}, "
          f"Avg Likes: {ours['avg_likes']:.0f}, "
          f"Engagement: {ours['engagement_rate']:.2f}%")
    if ours.get("note"):
        print(f"    Note: {ours['note']}")
    results.append(ours)

    print(f"\n[Instagram Graph API] Fetching {len(COMPETITOR_USERNAMES)} competitors...")
    for i, username in enumerate(COMPETITOR_USERNAMES, 1):
        print(f"    [{i}/{len(COMPETITOR_USERNAMES)}] @{username} ...", end=" ", flush=True)
        # Note: 競合はIG_USER_IDが必要。未設定の場合はスキップ
        row = fetch_account(username, "", f"@{username}", is_ours=False)
        row["competitor_id"] = f"COMP{i:03d}"
        if row.get("note"):
            print(f"Skipped ({row['note']})")
        else:
            print(f"OK: {row['followers']:,} followers")
        time.sleep(1)

        results.append(row)

    return results


def write_csv(results: list):
    fieldnames = [
        "entity", "entity_type", "store_id", "competitor_id", "source",
        "username", "ig_user_id",
        "followers", "following", "posts",
        "avg_likes", "avg_comments", "avg_reach", "avg_saved",
        "engagement_rate", "hashtag_reach", "stories_per_week",
        "reels_avg_views", "top_hashtags", "note",
        "lat", "lng",
    ]
    with open(OUTPUT_DIR / "instagram_metrics.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(results)
    print(f"\nWrote: instagram_metrics.csv ({len(results)} records)")


if __name__ == "__main__":
    if not ACCESS_TOKEN or ACCESS_TOKEN == "your_instagram_access_token_here":
        print("ERROR: Instagram Graph API credentials not configured.")
        print("  1. Go to https://developers.facebook.com/")
        print("  2. Create App (Type: Business) and add 'Instagram Graph API'")
        print("  3. Connect your Instagram Business account")
        print("  4. Get User Access Token via Graph API Explorer")
        print("  5. Set credentials in api_config.env")
        print("  6. Re-run this script")
        exit(1)

    print("\n=== Instagram Graph API データ取得 ===\n")
    results = fetch_all()
    write_csv(results)
    print("\nDone.")
