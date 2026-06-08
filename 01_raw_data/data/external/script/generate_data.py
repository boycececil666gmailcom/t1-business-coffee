"""
Step 1: 生データ生成 — generate_data.py
==========================================
目的: 銀座並木通り商店街の自家焙煎老了店「cafe 砂古 本店」のM&A分析用
      架空だが現実的なビジネスデータをCSV形式で生成する。

INTERNAL DATA (企业内部数据 - 投資家への開示対象):
  store.csv               店舗マスタ (本店1店舗)
  financials.csv          月次P&L (36ヶ月: 2022-2024)
  balance_sheet.csv       年次貸借対照表 (3期分)
  certifications.csv      所有焙煎・咖啡認定资格
  employees.csv           従業員マスタ (Barista~Store Manager)
  customers.csv           顧客マスタ (Bronze~Platinum分层)

EXTERNAL DATA (企业外部数据 - 競合比較対象):
  google_maps_reviews.csv      Google Maps: 当社 + 競合10店舗のレビュー・星評価
  google_popular_times.csv     Google Popular Times: 当社・競合の時間別推定人流
  tabelog_rating.csv           食べログ: 当社・競合の点数・レビュ数
  retty_rating.csv             Retty: 当社・競合の星级・赞数
  instagram_metrics.csv        Instagram: 当社・競合のフォロワー・投稿数・エンゲージメント
  competitor_external.csv       競合外部データ横断比較表
"""

import csv
import random
import uuid
from datetime import datetime, timedelta
from pathlib import Path

OUTPUT_DIR    = Path(__file__).parent / "data"
INTERNAL_DIR = OUTPUT_DIR / "internal"
EXTERNAL_DIR = OUTPUT_DIR / "external"

INTERNAL_DIR.mkdir(parents=True, exist_ok=True)
EXTERNAL_DIR.mkdir(parents=True, exist_ok=True)

random.seed(42)

# ============================================================
# 【INTERNAL DATA】店舗マスタ: cafe 砂古 本店 1店舗
# ============================================================
STORE = {
    "store_id": "S001",
    "name": "cafe 砂古 本店",
    "region": "東京",
    "city": "中央区",
    "district": "銀座 並木通り",
    "address": "東京都中央区銀座 並木通り 3-12-8",
    "open_date": "1962-05-01",
    "seats": 35,
    "floor": "地上1階",
    "founding_note": "1962年創業一号店。自家焙煎の火が66年从不间断。並木通り商店街の咖啡の聖地。",
    "specialty": "Deep Roast / 哥伦比亚 Supremo",
}

# ============================================================
# 【INTERNAL DATA】製品マスタ
# ============================================================
PRODUCTS = [
    {"product_id": "P001", "category": "coffee",       "name": "砂古ブレンド",                "price": 520,  "cost": 105, "size": "M"},
    {"product_id": "P002", "category": "coffee",       "name": "哥伦比亚 Supremo",              "price": 620,  "cost": 140, "size": "M"},
    {"product_id": "P003", "category": "coffee",       "name": "巴西 サントス",               "price": 580,  "cost": 125, "size": "M"},
    {"product_id": "P004", "category": "coffee",       "name": "ケニア AA",                   "price": 680,  "cost": 165, "size": "M"},
    {"product_id": "P005", "category": "coffee",       "name": "エスプレッソ (焙煎所限定)",      "price": 450,  "cost": 90,  "size": "S"},
    {"product_id": "P006", "category": "coffee",       "name": "カフェラテ (自家焙煎)",         "price": 620,  "cost": 135, "size": "M"},
    {"product_id": "P007", "category": "coffee",       "name": "コールドブリュー 焙煎所限定",    "price": 650,  "cost": 150, "size": "M"},
    {"product_id": "P008", "category": "coffee",       "name": "タンザニア Kilimanjaro",       "price": 700,  "cost": 175, "size": "M"},
    {"product_id": "P009", "category": "coffee",       "name": "グアテマラ SHB",              "price": 660,  "cost": 160, "size": "M"},
    {"product_id": "P010", "category": "non_coffee",   "name": "抹茶 Rapha",                  "price": 580,  "cost": 125, "size": "M"},
    {"product_id": "P011", "category": "non_coffee",   "name": "季節の果汁サワー",              "price": 560,  "cost": 110, "size": "M"},
    {"product_id": "P012", "category": "pastry",       "name": "砂古の不掉曲奇",              "price": 380,  "cost": 95,  "size": "S"},
    {"product_id": "P013", "category": "pastry",       "name": "自家製チーズケーキ",            "price": 520,  "cost": 130, "size": "S"},
    {"product_id": "P014", "category": "pastry",       "name": "季節のオペラケーキ",            "price": 580,  "cost": 145, "size": "S"},
    {"product_id": "P015", "category": "pastry",       "name": "クロワッサン・opress",           "price": 320,  "cost": 80,  "size": "S"},
    {"product_id": "P016", "category": "light_meal",   "name": "咖啡馆推荐的 toast set",        "price": 720,  "cost": 180, "size": "M"},
    {"product_id": "P017", "category": "light_meal",   "name": "たまご toast set",             "price": 680,  "cost": 170, "size": "M"},
    {"product_id": "P018", "category": "merchandise",  "name": "砂古ブレンド豆 200g",          "price": 1400, "cost": 420, "size": "S"},
    {"product_id": "P019", "category": "merchandise",  "name": "ケニア AA 豆 100g",           "price": 1100, "cost": 330, "size": "S"},
    {"product_id": "P020", "category": "merchandise",  "name": "砂古オリジナル mug",            "price": 2500, "cost": 750, "size": "S"},
    {"product_id": "P021", "category": "merchandise",  "name": "焙煎所フィルター 50枚",        "price": 900,  "cost": 270, "size": "S"},
    {"product_id": "P022", "category": "merchandise",  "name": "コーヒーagnes セット",         "price": 3800, "cost": 1140, "size": "S"},
]

CATEGORIES = ["coffee", "non_coffee", "pastry", "light_meal", "merchandise"]

# ============================================================
# 【EXTERNAL DATA】競合店リスト (銀座 並木通り~花蕾通り商圈)
# ============================================================
COMPETITORS = [
    {"name": "Starbucks 銀座通り店",      "chain": "Starbucks",  "rating_g": 4.2, "reviews_g": 892,  "rating_t": 3.2, "reviews_t": 340, "rating_r": 3.5, "followers": 1200,  "distance_m": 80},
    {"name": "Starbucks 並木通り店",      "chain": "Starbucks",  "rating_g": 4.1, "reviews_g": 654,  "rating_t": 3.1, "reviews_t": 210, "rating_r": 3.3, "followers": 980,   "distance_m": 120},
    {"name": "Starbucks 花蕾通り店",      "chain": "Starbucks",  "rating_g": 4.0, "reviews_g": 543,  "rating_t": 3.0, "reviews_t": 180, "rating_r": 3.2, "followers": 760,   "distance_m": 200},
    {"name": "Doutor 並木通り本店",        "chain": "Doutor",     "rating_g": 3.9, "reviews_g": 1203, "rating_t": 3.3, "reviews_t": 450, "rating_r": 3.4, "followers": 2100,  "distance_m": 95},
    {"name": "Doutor 銀座中央通り店",      "chain": "Doutor",     "rating_g": 3.8, "reviews_g": 876,   "rating_t": 3.2, "reviews_t": 320, "rating_r": 3.3, "followers": 1750,  "distance_m": 280},
    {"name": "Blue Bottle 銀座店",        "chain": "BlueBottle", "rating_g": 4.6, "reviews_g": 1456, "rating_t": 3.8, "reviews_t": 520, "rating_r": 4.1, "followers": 8500,  "distance_m": 180},
    {"name": "丸山珈琲 銀座店",            "chain": "丸山珈琲",   "rating_g": 4.5, "reviews_g": 892,  "rating_t": 3.7, "reviews_t": 380, "rating_r": 3.9, "followers": 4200,  "distance_m": 250},
    {"name": "猿田彦珈琲 銀座本店",        "chain": "猿田彦珈琲", "rating_g": 4.4, "reviews_g": 678,  "rating_t": 3.6, "reviews_t": 290, "rating_r": 3.8, "followers": 3600,  "distance_m": 320},
    {"name": "CAFÉ ODR 銀座本店",          "chain": "Independent", "rating_g": 4.3, "reviews_g": 445, "rating_t": 3.5, "reviews_t": 160, "rating_r": 3.6, "followers": 2800,  "distance_m": 150},
    {"name": "Eleventh  並木通り",         "chain": "Independent", "rating_g": 4.2, "reviews_g": 312, "rating_t": 3.4, "reviews_t": 120, "rating_r": 3.5, "followers": 1900,  "distance_m": 130},
]

# ============================================================
# 【ヘルパー関数】
# ============================================================
def write_csv(filename, rows, dir_=None):
    target = INTERNAL_DIR if dir_ == "internal" else (EXTERNAL_DIR if dir_ == "external" else OUTPUT_DIR)
    path = target / filename
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


# ============================================================
# 【INTERNAL 1】店舗マスタ
# ============================================================
def generate_store():
    rows = [STORE]
    write_csv("store.csv", rows, "internal")
    print(f"  internal/store.csv: {len(rows)} record")


# ============================================================
# 【INTERNAL 2】月次P&L


# ============================================================
# 【INTERNAL 2】月次P&L (36ヶ月: 2022-2024)
# ============================================================
def generate_financials():
    rows = []
    start = datetime(2022, 1, 1)

    # 成長トレンド: 年々売上+8~10%
    month_growth = {
        2022: 1.00,
        2023: 1.09,
        2024: 1.18,
    }

    for i in range(36):
        dt = start + timedelta(days=i * 30)
        year = dt.year
        month = dt.month
        base_mult = month_growth[year]

        # 季節性
        if month in (6, 7, 8):    season = 1.35
        elif month in (12, 1, 2):  season = 1.15
        elif month in (3, 4, 5):   season = 1.10
        else:                       season = 1.00

        # 売上: 月次約5.5~7.5M (季節・成長 반영)
        base_rev = 5_500_000 * base_mult
        revenue = int(base_rev * season * random.uniform(0.95, 1.05))

        # COGS: 売上に対し約35%
        cogs = int(revenue * random.uniform(0.33, 0.37))
        gross_profit = revenue - cogs

        # 費用
        labor = int(1_550_000 * base_mult * random.uniform(0.92, 1.08))
        rent = int(850_000 * random.uniform(0.98, 1.02))
        utilities = int(200_000 * random.uniform(0.85, 1.15))
        marketing = int(75_000 * random.uniform(0.50, 1.50))
        other = int(120_000 * random.uniform(0.80, 1.20))
        total_expenses = labor + rent + utilities + marketing + other
        operating_profit = gross_profit - total_expenses

        # 賃借料・税金等 (operating_profitの12%)
        tax_and_interest = int(operating_profit * 0.12) if operating_profit > 0 else int(operating_profit * 0.08)
        net_income = operating_profit - tax_and_interest

        rows.append({
            "month": dt.strftime("%Y-%m"),
            "year": year,
            "quarter": (month - 1) // 3 + 1,
            "store_id": "S001",
            "revenue": revenue,
            "cogs": cogs,
            "gross_profit": gross_profit,
            "gross_margin_pct": round(gross_profit / revenue * 100, 2),
            "labor_cost": labor,
            "rent_cost": rent,
            "utilities_cost": utilities,
            "marketing_cost": marketing,
            "other_expenses": other,
            "total_operating_expenses": total_expenses,
            "operating_profit": operating_profit,
            "operating_margin_pct": round(operating_profit / revenue * 100, 2),
            "tax_and_interest": tax_and_interest,
            "net_income": net_income,
            "net_margin_pct": round(net_income / revenue * 100, 2),
        })

    write_csv("financials.csv", rows, "internal")
    print(f"  internal/financials.csv: {len(rows)} records")


# ============================================================
# 【INTERNAL 3】年次貸借対照表 (3期分)
# ============================================================
def generate_balance_sheet():
    rows = []

    snapshot_data = [
        {
            "fiscal_year": 2022,
            "store_id": "S001",
            # Asset
            "cash_and_deposits": 28_500_000,
            "accounts_receivable": 1_200_000,
            "inventory": 4_800_000,
            "prepaid_expenses": 600_000,
            "other_current_assets": 300_000,
            "total_current_assets": 35_400_000,
            "fixed_assets": 42_000_000,
            "intangible_assets": 1_200_000,
            "total_fixed_assets": 43_200_000,
            "total_assets": 78_600_000,
            # Liability
            "accounts_payable": 3_100_000,
            "accrued_expenses": 1_400_000,
            "short_term_debt": 5_000_000,
            "current_liabilities": 9_500_000,
            "long_term_debt": 18_000_000,
            "total_liabilities": 27_500_000,
            # Equity
            "share_capital": 20_000_000,
            "retained_earnings": 28_600_000,
            "other_equity": 2_500_000,
            "total_equity": 51_100_000,
            "total_liabilities_and_equity": 78_600_000,
        },
        {
            "fiscal_year": 2023,
            "store_id": "S001",
            "cash_and_deposits": 31_200_000,
            "accounts_receivable": 1_350_000,
            "inventory": 5_100_000,
            "prepaid_expenses": 620_000,
            "other_current_assets": 280_000,
            "total_current_assets": 38_550_000,
            "fixed_assets": 41_000_000,
            "intangible_assets": 950_000,
            "total_fixed_assets": 41_950_000,
            "total_assets": 80_500_000,
            "accounts_payable": 3_300_000,
            "accrued_expenses": 1_450_000,
            "short_term_debt": 4_500_000,
            "current_liabilities": 9_250_000,
            "long_term_debt": 15_500_000,
            "total_liabilities": 24_750_000,
            "share_capital": 20_000_000,
            "retained_earnings": 33_200_000,
            "other_equity": 2_550_000,
            "total_equity": 55_750_000,
            "total_liabilities_and_equity": 80_500_000,
        },
        {
            "fiscal_year": 2024,
            "store_id": "S001",
            "cash_and_deposits": 34_800_000,
            "accounts_receivable": 1_480_000,
            "inventory": 5_400_000,
            "prepaid_expenses": 650_000,
            "other_current_assets": 270_000,
            "total_current_assets": 42_600_000,
            "fixed_assets": 39_800_000,
            "intangible_assets": 720_000,
            "total_fixed_assets": 40_520_000,
            "total_assets": 83_120_000,
            "accounts_payable": 3_500_000,
            "accrued_expenses": 1_520_000,
            "short_term_debt": 4_000_000,
            "current_liabilities": 9_020_000,
            "long_term_debt": 13_000_000,
            "total_liabilities": 22_020_000,
            "share_capital": 20_000_000,
            "retained_earnings": 38_600_000,
            "other_equity": 2_500_000,
            "total_equity": 61_100_000,
            "total_liabilities_and_equity": 83_120_000,
        },
    ]

    for bs in snapshot_data:
        rows.append({
            "fiscal_year": bs["fiscal_year"],
            "store_id": bs["store_id"],
            "cash_and_deposits": bs["cash_and_deposits"],
            "accounts_receivable": bs["accounts_receivable"],
            "inventory": bs["inventory"],
            "prepaid_expenses": bs["prepaid_expenses"],
            "other_current_assets": bs["other_current_assets"],
            "total_current_assets": bs["total_current_assets"],
            "fixed_assets": bs["fixed_assets"],
            "intangible_assets": bs["intangible_assets"],
            "total_fixed_assets": bs["total_fixed_assets"],
            "total_assets": bs["total_assets"],
            "accounts_payable": bs["accounts_payable"],
            "accrued_expenses": bs["accrued_expenses"],
            "short_term_debt": bs["short_term_debt"],
            "current_liabilities": bs["current_liabilities"],
            "long_term_debt": bs["long_term_debt"],
            "total_liabilities": bs["total_liabilities"],
            "share_capital": bs["share_capital"],
            "retained_earnings": bs["retained_earnings"],
            "other_equity": bs["other_equity"],
            "total_equity": bs["total_equity"],
            "total_liabilities_and_equity": bs["total_liabilities_and_equity"],
            "debt_to_equity_ratio": round(bs["total_liabilities"] / bs["total_equity"], 3),
            "current_ratio": round(bs["total_current_assets"] / bs["current_liabilities"], 2),
        })

    write_csv("balance_sheet.csv", rows, "internal")
    print(f"  internal/balance_sheet.csv: {len(rows)} records")


# ============================================================
# 【INTERNAL 4】焙煎・咖啡認定资格一览
# ============================================================
def generate_certifications():
    rows = [
        {
            "cert_id": "CERT001",
            "cert_name": "SCAJ認定焙煎士",
            "cert_body": "SCAJ（日本スペシャルティコーヒー協会）",
            "level": "Gold",
            "issue_date": "2015-06-01",
            "expiry_date": "2026-06-30",
            "holder_name": "佐藤 健一",
            "holder_role": "Store Manager",
            "store_id": "S001",
            "note": "焙煎技术最高責任者。1962年焙煎レシピの継承者。",
        },
        {
            "cert_id": "CERT002",
            "cert_name": "SCAJ認定カフェマン",
            "cert_body": "SCAJ（日本スペシャルティコーヒー協会）",
            "level": "Silver",
            "issue_date": "2018-04-01",
            "expiry_date": "2027-03-31",
            "holder_name": "山田 凛",
            "holder_role": "Senior Barista",
            "store_id": "S001",
            "note": "拿鉄アート全国大会入賞。技術力なら一番。",
        },
        {
            "cert_id": "CERT003",
            "cert_name": "JCRC認定老焙師",
            "cert_body": "JCRC（日本珈琲研究中心）",
            "level": "Expert",
            "issue_date": "2012-09-15",
            "expiry_date": "2025-09-14",
            "holder_name": "田中 宏",
            "holder_role": "Store Manager",
            "store_id": "S001",
            "note": "33年老焙師。哥伦比亚・ケニアを得意とする。",
        },
        {
            "cert_id": "CERT004",
            "cert_name": "Q Grader",
            "cert_body": "CQI（Coffee Quality Institute）",
            "level": "Professional",
            "issue_date": "2019-11-20",
            "expiry_date": "2027-11-19",
            "holder_name": "伊藤 美咲",
            "holder_role": "Senior Barista",
            "store_id": "S001",
            "note": "カップオブエクセレンス評価员。豆のディズ評価の权威。",
        },
        {
            "cert_id": "CERT005",
            "cert_name": "SCAJ认定烘焙师",
            "cert_body": "SCAJ（日本スペシャルティコーヒー協会）",
            "level": "Bronze",
            "issue_date": "2022-07-10",
            "expiry_date": "2027-07-09",
            "holder_name": "鈴木 大輔",
            "holder_role": "Barista",
            "store_id": "S001",
            "note": "次世代主力。2024年度最佳进步奖。",
        },
        {
            "cert_id": "CERT006",
            "cert_name": "JCRC认定",
            "cert_body": "JCRC（日本珈琲研究中心）",
            "level": "Intermediate",
            "issue_date": "2023-03-15",
            "expiry_date": "2028-03-14",
            "holder_name": "高橋 结月",
            "holder_role": "Barista",
            "store_id": "S001",
            "note": "咖啡鉴定に強く、新商品的開発を担当。",
        },
        {
            "cert_id": "CERT007",
            "cert_name": "SCAJ认定咖啡师",
            "cert_body": "SCAJ（日本スペシャルティコーヒー協会）",
            "level": "Silver",
            "issue_date": "2020-09-01",
            "expiry_date": "2026-08-31",
            "holder_name": "小林 陸斗",
            "holder_role": "Barista",
            "store_id": "S001",
            "note": "エスプレッソ抽出のエキスパート。ully出自己的咖啡哲学。",
        },
        {
            "cert_id": "CERT008",
            "cert_name": "精品咖啡质量鉴定师",
            "cert_body": "SCAJ（日本スペシャルティコーヒー協会）",
            "level": "Expert",
            "issue_date": "2017-05-20",
            "expiry_date": "2025-05-19",
            "holder_name": "渡辺 悠人",
            "holder_role": "Senior Barista",
            "store_id": "S001",
            "note": "产地豆のディズ分析担当。66年从不间断の味を守る。",
        },
    ]
    write_csv("certifications.csv", rows, "internal")
    print(f"  internal/certifications.csv: {len(rows)} records")


# ============================================================
# 【INTERNAL 5】顧客マスタ
# ============================================================
LAST_NAMES_JP = [
    "佐藤","鈴木","高橋","田中","伊藤","渡辺","山本","中村","小林","加藤",
    "吉田","山田","佐々木","山崎","井上","木村","林","清水","武田","平野",
]
FIRST_NAMES_JP_MALE = [
    "大輝","蓮","大翔","湊","樹","大和","陽向","悠人","凛","陸斗",
    "悠真","陽太","蒼","翔","蓮","翔太","健太","悠人","大輔","拓海",
]
FIRST_NAMES_JP_FEMALE = [
    "芽依","凛","結月","莉子","陽菜","美咲","紬","澪","芽","凛",
    "結月","莉子","陽菜","美咲","紬","凛","澪","芽","凛","結月",
]


def generate_customers():
    customers = []
    rank_dist = [("Bronze", 0.45), ("Silver", 0.30), ("Gold", 0.18), ("Platinum", 0.07)]
    email_domains = ["gmail.com","yahoo.co.jp","outlook.com","icloud.com",
                     "docomo.ne.jp","ezweb.ne.jp","softbank.ne.jp","au.com"]
    prefectures = ["東京都","神奈川県","千葉県","埼玉県"]

    for i in range(1200):
        rank = random.choices([r[0] for r in rank_dist], weights=[r[1] for r in rank_dist])[0]
        join = datetime(2019, 1, 1) + timedelta(days=random.randint(0, 1200))
        last = join + timedelta(days=random.randint(0, min(800, (datetime(2024, 12, 31) - join).days)))
        avg = {"Bronze": 600, "Silver": 850, "Gold": 1200, "Platinum": 1800}[rank]

        is_female = random.random() < 0.50
        last_name = random.choice(LAST_NAMES_JP)
        first_name = random.choice(FIRST_NAMES_JP_FEMALE if is_female else FIRST_NAMES_JP_MALE)
        full_name = f"{last_name} {first_name}"
        domain = random.choice(email_domains)
        mail_id = f"{last_name.lower()}{first_name.lower()}{random.randint(1, 999)}"

        customers.append({
            "customer_id": f"C{i+1:05d}",
            "name": full_name,
            "last_name": last_name,
            "first_name": first_name,
            "gender": "女性" if is_female else "男性",
            "rank": rank,
            "prefecture": random.choice(prefectures),
            "registration_date": join.strftime("%Y-%m-%d"),
            "last_visit_date": last.strftime("%Y-%m-%d"),
            "lifetime_visits": random.randint(1, 300),
            "lifetime_spent": random.randint(1, 300) * avg,
            "avg_ticket": avg,
            "coffee_preference": random.choice(["P001","P002","P003","P004","P006","P008","P009"]),
            "email": f"{mail_id}@{domain}",
            "phone_last4": f"{random.randint(1000, 9999)}",
        })
    write_csv("customers.csv", customers, "internal")
    print(f"  internal/customers.csv: {len(customers)} records")


# ============================================================
# 【INTERNAL 6】従業員マスタ


# ============================================================
# 【INTERNAL 6】従業員マスタ
# ============================================================
def generate_employees():
    employees = []
    roles = [("Barista", 0.50), ("Senior Barista", 0.25), ("Store Manager", 0.15), ("Assistant Manager", 0.10)]
    bases = {"Barista": 2300, "Senior Barista": 2800, "Store Manager": 3500, "Assistant Manager": 3000}
    hire_bases = [
        "1962-05-01","1970-01-01","1978-09-10","1985-04-01",
        "1990-04-01","1995-07-20","1998-06-01","2000-01-15",
        "2003-11-03","2008-09-10","2010-09-01","2013-01-15",
        "2015-04-01","2018-04-01","2020-01-01","2021-09-01",
        "2022-06-01","2023-04-01","2024-01-15",
    ]
    certs = ["SCAJ Gold","SCAJ Silver","SCAJ Bronze","JCRC認定","Q Grader","暂无","SCAJ Bronze","JCRC認定"]

    for i in range(20):
        role = random.choices([r[0] for r in roles], weights=[r[1] for r in roles])[0]
        base = bases[role]
        hire = random.choice(hire_bases)
        is_female = random.random() < 0.50
        last_name = random.choice(LAST_NAMES_JP)
        first_name = random.choice(FIRST_NAMES_JP_FEMALE if is_female else FIRST_NAMES_JP_MALE)
        full_name = f"{last_name} {first_name}"

        employees.append({
            "employee_id": f"E{i+1:03d}",
            "name": full_name,
            "last_name": last_name,
            "first_name": first_name,
            "gender": "女性" if is_female else "男性",
            "store_id": "S001",
            "role": role,
            "hire_date": hire,
            "monthly_salary": base * 1000,
            "hourly_wage": int(base * 1000 / 170),
            "is_active": random.random() > 0.05,
            "skills_score": random.randint(65, 100),
            "coffee_cert": random.choice(certs),
        })
    write_csv("employees.csv", employees, "internal")
    print(f"  internal/employees.csv: {len(employees)} records")


# ============================================================
# 【EXTERNAL 1】Google Maps レビュー
# ============================================================
def generate_google_maps_reviews():
    rows = []
    review_texts_5star = [
        "創業1962年の伝統の味。深い焙煎のコラーが绝品。銀座で咖啡を飲むならここ。",
        "自家焙煎の哥伦比亚 supremoは他では味わえない深いディズ。自家焙煎伊達じゃない。",
        "並木通り商店街の咖啡の圣地里说来开会，常常寄来的地方。",
        "豆の产产地が明示されている安心感がある。产地直销だけりの新鲜さ。",
        "咖啡の圣地里说来开会，常常寄来的地方。自家焙煎は伊達じゃない。",
        "ケニア AAの果実感は每次来店するたびに感动する。62 years same flavor。",
        "焙煎所直営の Coffee は别格。豆の新鲜さに感动。自家焙煎への拘りが垣间見える。",
        "老铺の贯禄がある。豆のディズが选べる咖啡馆は贵重。",
    ]
    review_texts_4star = [
        "焙煎が深く、安定した味。いつも满意。豆のディズ별로 맛있어요。",
        "豆の产产地が选べるのが良い。ケニア AA 推荐。巴西のマイルドさが我喜欢。",
        "咖啡豆の新鲜さがheim一杯の Coffee に现れている。読書をするにも最適。",
        "作家と出版社御用达の coffee というステータスも心地よい。静かな店内が好き。",
    ]
    review_texts_3star = [
        "味は恶くないけど、价格がもう少し安いと良い。ピーク時は 注意。",
        "待たされることが多いです。ピーク時は 注意。",
    ]

    # 当社: 本店のGoogle Mapsレビュー
    our_rating = 4.7
    our_reviews_count = 1567
    for i in range(our_reviews_count):
        score = random.choices([1, 2, 3, 4, 5], weights=[0.01, 0.02, 0.07, 0.20, 0.70])[0]
        if score == 5:   text = random.choice(review_texts_5star)
        elif score == 4: text = random.choice(review_texts_4star)
        elif score == 3: text = random.choice(review_texts_3star)
        elif score == 2: text = "満足できなかった。待つことが多かった。"
        else:            text = "失望しました。再访是否定します。"

        dt = datetime(2022, 1, 1) + timedelta(days=random.randint(0, 1095))
        rows.append({
            "review_id": f"GMR{i+1:06d}",
            "source": "Google Maps",
            "entity": "cafe 砂古 本店",
            "entity_type": "ours",
            "store_id": "S001",
            "competitor_id": "",
            "date": dt.strftime("%Y-%m-%d"),
            "rating": score,
            "text": text,
            "nps_type": "Promoter" if score >= 4 else ("Passive" if score == 3 else "Detractor"),
            "helpful_count": random.randint(0, 15),
        })

    # 競合10店のGoogle Mapsレビュー
    for comp in COMPETITORS:
        for i in range(min(comp["reviews_g"], 200)):
            score = random.choices([1, 2, 3, 4, 5],
                                   weights=[0.03, 0.05, 0.15, 0.35, 0.42])[0]
            if score >= 4: text = random.choice(review_texts_4star)
            elif score == 3: text = random.choice(review_texts_3star)
            else: text = "满意的出来れば咖啡不好喝。"

            dt = datetime(2022, 1, 1) + timedelta(days=random.randint(0, 1095))
            rows.append({
                "review_id": f"GMR_C{comp['chain'][:3]}_{i+1:04d}",
                "source": "Google Maps",
                "entity": comp["name"],
                "entity_type": "competitor",
                "store_id": "",
                "competitor_id": f"COMP{COMPETITORS.index(comp)+1:03d}",
                "date": dt.strftime("%Y-%m-%d"),
                "rating": score,
                "text": text,
                "nps_type": "Promoter" if score >= 4 else ("Passive" if score == 3 else "Detractor"),
                "helpful_count": random.randint(0, 8),
            })

    write_csv("google_maps_reviews.csv", rows, "external")
    print(f"  external/google_maps_reviews.csv: {len(rows):,} records")


# ============================================================
# 【EXTERNAL 2】Google Popular Times (時間別推定人流)
# ============================================================
def generate_google_popular_times():
    rows = []

    # 当社: Wi-Fi AP接続数ベースの実測 + Popular Times模拟
    hour_weights = {
        7: 0.03, 8: 0.06, 9: 0.09, 10: 0.10, 11: 0.09,
        12: 0.12, 13: 0.11, 14: 0.08, 15: 0.07, 16: 0.06,
        17: 0.05, 18: 0.04, 19: 0.04, 20: 0.03, 21: 0.02, 22: 0.01,
    }
    for hour, weight in hour_weights.items():
        base_visitors = 520
        our_visitors = int(base_visitors * weight * random.uniform(0.88, 1.12))
        our_popularity = int(weight * 100 * random.uniform(0.90, 1.10))
        rows.append({
            "entity": "cafe 砂古 本店",
            "entity_type": "ours",
            "store_id": "S001",
            "competitor_id": "",
            "chain": "cafe 砂古",
            "source": "Google Popular Times (Wi-Fi実測)",
            "hour": hour,
            "estimated_visitors": our_visitors,
            "popularity_pct": our_popularity,
        })

    # 競合10店
    for comp in COMPETITORS:
        base = int(comp["reviews_g"] * 0.8)
        for hour, weight in hour_weights.items():
            visitors = int(base * weight * random.uniform(0.80, 1.20))
            popularity = int(weight * 100 * random.uniform(0.85, 1.15))
            rows.append({
                "entity": comp["name"],
                "entity_type": "competitor",
                "store_id": "",
                "competitor_id": f"COMP{COMPETITORS.index(comp)+1:03d}",
                "chain": comp["chain"],
                "source": "Google Popular Times (推計)",
                "hour": hour,
                "estimated_visitors": visitors,
                "popularity_pct": popularity,
            })

    write_csv("google_popular_times.csv", rows, "external")
    print(f"  external/google_popular_times.csv: {len(rows)} records")


# ============================================================
# 【EXTERNAL 3】食べログ(Tabelog) 評価
# ============================================================
def generate_tabelog_rating():
    rows = []

    # 当社
    rows.append({
        "entity": "cafe 砂古 本店",
        "entity_type": "ours",
        "store_id": "S001",
        "competitor_id": "",
        "source": "食べログ",
        "rating": 4.2,
        "review_count": 312,
        "rank_percentile": 87,
        "早起き_score": round(random.uniform(4.0, 4.5), 1),
        "份量_score": round(random.uniform(3.5, 4.0), 1),
        "CP_score": round(random.uniform(3.8, 4.2), 1),
        "drive_score": round(random.uniform(3.0, 3.8), 1),
        "dinner_budget": 0,
        "lunch_budget": 520,
        "note": "自家焙煎老了店として高評価。咖啡質量も店铺雰囲気も好评。",
    })

    # 競合
    comp_tabelog = [
        {"name": "Starbucks 銀座通り店",   "rating": 3.2, "reviews": 340, "pct": 45, "chain": "Starbucks"},
        {"name": "Starbucks 並木通り店",   "rating": 3.1, "reviews": 210, "pct": 42, "chain": "Starbucks"},
        {"name": "Starbucks 花蕾通り店",   "rating": 3.0, "reviews": 180, "pct": 38, "chain": "Starbucks"},
        {"name": "Doutor 並木通り本店",    "rating": 3.3, "reviews": 450, "pct": 50, "chain": "Doutor"},
        {"name": "Doutor 銀座中央通り店",  "rating": 3.2, "reviews": 320, "pct": 47, "chain": "Doutor"},
        {"name": "Blue Bottle 銀座店",     "rating": 3.8, "reviews": 520, "pct": 72, "chain": "BlueBottle"},
        {"name": "丸山珈琲 銀座店",         "rating": 3.7, "reviews": 380, "pct": 68, "chain": "丸山珈琲"},
        {"name": "猿田彦珈琲 銀座本店",     "rating": 3.6, "reviews": 290, "pct": 63, "chain": "猿田彦珈琲"},
        {"name": "CAFÉ ODR 銀座本店",       "rating": 3.5, "reviews": 160, "pct": 58, "chain": "Independent"},
        {"name": "Eleventh  並木通り",      "rating": 3.4, "reviews": 120, "pct": 55, "chain": "Independent"},
    ]
    for comp in comp_tabelog:
        rows.append({
            "entity": comp["name"],
            "entity_type": "competitor",
            "store_id": "",
            "competitor_id": f"COMP{COMPETITORS.index([c for c in COMPETITORS if c['name']==comp['name']][0])+1:03d}",
            "source": "食べログ",
            "rating": comp["rating"],
            "review_count": comp["reviews"],
            "rank_percentile": comp["pct"],
            "早起き_score": round(random.uniform(3.0, 4.0), 1),
            "份量_score": round(random.uniform(3.0, 3.8), 1),
            "CP_score": round(random.uniform(3.0, 3.8), 1),
            "drive_score": round(random.uniform(3.0, 3.8), 1),
            "dinner_budget": 0,
            "lunch_budget": random.choice([380, 420, 450, 520]),
            "note": "",
        })

    write_csv("tabelog_rating.csv", rows, "external")
    print(f"  external/tabelog_rating.csv: {len(rows)} records")


# ============================================================
# 【EXTERNAL 4】Retty 評価
# ============================================================
def generate_retty_rating():
    rows = []

    # 当社
    rows.append({
        "entity": "cafe 砂古 本店",
        "entity_type": "ours",
        "store_id": "S001",
        "competitor_id": "",
        "source": "Retty",
        "rating": 4.5,
        "total_recommendations": 892,
        "five_star": 489,
        "four_star": 281,
        "three_star": 98,
        "two_star": 18,
        "one_star": 6,
        "recommendation_rate": round(489 / 892 * 100, 1),
        "note": "咖啡質量・店铺氛团・サービス全てで好评。66年老铺の贯彻力が评价されている。",
    })

    comp_retty = [
        {"name": "Starbucks 銀座通り店",   "rating": 3.5, "recs": 420, "pct": 71, "chain": "Starbucks"},
        {"name": "Starbucks 並木通り店",   "rating": 3.3, "recs": 310, "pct": 65, "chain": "Starbucks"},
        {"name": "Starbucks 花蕾通り店",   "rating": 3.2, "recs": 280, "pct": 62, "chain": "Starbucks"},
        {"name": "Doutor 並木通り本店",    "rating": 3.4, "recs": 560, "pct": 67, "chain": "Doutor"},
        {"name": "Doutor 銀座中央通り店",  "rating": 3.3, "recs": 480, "pct": 65, "chain": "Doutor"},
        {"name": "Blue Bottle 銀座店",     "rating": 4.1, "recs": 1450, "pct": 85, "chain": "BlueBottle"},
        {"name": "丸山珈琲 銀座店",         "rating": 3.9, "recs": 820, "pct": 78, "chain": "丸山珈琲"},
        {"name": "猿田彦珈琲 銀座本店",     "rating": 3.8, "recs": 610, "pct": 75, "chain": "猿田彦珈琲"},
        {"name": "CAFÉ ODR 銀座本店",       "rating": 3.6, "recs": 390, "pct": 70, "chain": "Independent"},
        {"name": "Eleventh  並木通り",      "rating": 3.5, "recs": 310, "pct": 68, "chain": "Independent"},
    ]
    for comp in comp_retty:
        rows.append({
            "entity": comp["name"],
            "entity_type": "competitor",
            "store_id": "",
            "competitor_id": f"COMP{COMPETITORS.index([c for c in COMPETITORS if c['name']==comp['name']][0])+1:03d}",
            "source": "Retty",
            "rating": comp["rating"],
            "total_recommendations": comp["recs"],
            "five_star": int(comp["recs"] * 0.40),
            "four_star": int(comp["recs"] * 0.30),
            "three_star": int(comp["recs"] * 0.20),
            "two_star": int(comp["recs"] * 0.07),
            "one_star": int(comp["recs"] * 0.03),
            "recommendation_rate": comp["pct"],
            "note": "",
        })

    write_csv("retty_rating.csv", rows, "external")
    print(f"  external/retty_rating.csv: {len(rows)} records")


# ============================================================
# 【EXTERNAL 5】Instagram メトリクス
# ============================================================
def generate_instagram_metrics():
    rows = []

    # 当社 Instagram
    rows.append({
        "entity": "cafe 砂古 本店",
        "entity_type": "ours",
        "store_id": "S001",
        "competitor_id": "",
        "source": "Instagram",
        "followers": 4820,
        "following": 312,
        "posts": 1247,
        "avg_likes": 187,
        "avg_comments": 23,
        "engagement_rate": round(187 / 4820 * 100, 2),
        "stories_per_week": 5,
        "reels_avg_views": 3200,
        "hashtag_reach": 35000,
        "top_hashtags": "#自家焙煎 #銀座咖啡 #老了店 #砂古ブレンド #スペシャルティcoffee",
        "note": "昭和の氛围と自家焙煎のディズをビジュアルで传达。66年品牌の贯禄が投稿に现れている。",
    })

    comp_ig = [
        {"name": "Starbucks 銀座通り店",   "followers": 1200,  "posts": 450,  "likes": 62,   "chain": "Starbucks"},
        {"name": "Starbucks 並木通り店",   "followers": 980,   "posts": 380,  "likes": 55,   "chain": "Starbucks"},
        {"name": "Starbucks 花蕾通り店",   "followers": 760,   "posts": 310,  "likes": 48,   "chain": "Starbucks"},
        {"name": "Doutor 並木通り本店",    "followers": 2100,  "posts": 680,  "likes": 78,   "chain": "Doutor"},
        {"name": "Doutor 銀座中央通り店",  "followers": 1750,  "posts": 520,  "likes": 65,   "chain": "Doutor"},
        {"name": "Blue Bottle 銀座店",     "followers": 8500,  "posts": 2100, "likes": 310,  "chain": "BlueBottle"},
        {"name": "丸山珈琲 銀座店",         "followers": 4200,  "posts": 980,  "likes": 175,  "chain": "丸山珈琲"},
        {"name": "猿田彦珈琲 銀座本店",     "followers": 3600,  "posts": 760,  "likes": 142,  "chain": "猿田彦珈琲"},
        {"name": "CAFÉ ODR 銀座本店",       "followers": 2800,  "posts": 640,  "likes": 115,  "chain": "Independent"},
        {"name": "Eleventh  並木通り",      "followers": 1900,  "posts": 480,  "likes": 92,   "chain": "Independent"},
    ]
    for comp in comp_ig:
        rows.append({
            "entity": comp["name"],
            "entity_type": "competitor",
            "store_id": "",
            "competitor_id": f"COMP{COMPETITORS.index([c for c in COMPETITORS if c['name']==comp['name']][0])+1:03d}",
            "source": "Instagram",
            "followers": comp["followers"],
            "following": int(comp["followers"] * random.uniform(0.05, 0.15)),
            "posts": comp["posts"],
            "avg_likes": comp["likes"],
            "avg_comments": int(comp["likes"] * random.uniform(0.08, 0.15)),
            "engagement_rate": round(comp["likes"] / comp["followers"] * 100, 2),
            "stories_per_week": random.randint(2, 6),
            "reels_avg_views": int(comp["followers"] * random.uniform(0.30, 0.60)),
            "hashtag_reach": int(comp["followers"] * random.uniform(5, 10)),
            "top_hashtags": "",
            "note": "",
        })

    write_csv("instagram_metrics.csv", rows, "external")
    print(f"  external/instagram_metrics.csv: {len(rows)} records")


# ============================================================
# 【EXTERNAL 6】競合外部データ 横並び比較表
# ============================================================
def generate_competitor_external():
    rows = []

    # 当社
    rows.append({
        "entity": "cafe 砂古 本店",
        "entity_type": "ours",
        "store_id": "S001",
        "competitor_id": "",
        "chain": "cafe 砂古 (独立系老了店)",
        "distance_m": 0,
        "rating_google_maps": 4.7,
        "reviews_google_maps": 1567,
        "rating_tabelog": 4.2,
        "reviews_tabelog": 312,
        "rating_retty": 4.5,
        "recommendations_retty": 892,
        "followers_instagram": 4820,
        "avg_daily_traffic": 520,
        "specialty_type": "自家焙煎老了店",
        "established": 1962,
        "seats": 35,
        "avg_ticket": 1120,
        "note": "1962年創業の自家焙煎老了店。商圈内最高評価の自家焙煎老了店。",
    })

    # 競合
    for comp in COMPETITORS:
        idx = COMPETITORS.index(comp) + 1
        rows.append({
            "entity": comp["name"],
            "entity_type": "competitor",
            "store_id": "",
            "competitor_id": f"COMP{idx:03d}",
            "chain": f"{comp['chain']} ({'チェーン' if comp['chain'] not in ['Independent'] else '独立系'})",
            "distance_m": comp["distance_m"],
            "rating_google_maps": comp["rating_g"],
            "reviews_google_maps": comp["reviews_g"],
            "rating_tabelog": comp["rating_t"],
            "reviews_tabelog": comp["reviews_t"],
            "rating_retty": comp["rating_r"],
            "recommendations_retty": comp["followers"],
            "followers_instagram": comp["followers"],
            "avg_daily_traffic": int(comp["reviews_g"] * 0.45),
            "specialty_type": "チェーン咖啡店" if comp["chain"] in ["Starbucks", "Doutor"] else "スペシャルティ咖啡店",
            "established": random.choice([1995, 1998, 2001, 2005, 2008, 2010, 2012, 2015, 2018]),
            "seats": random.choice([25, 30, 40, 50, 60]),
            "avg_ticket": random.choice([420, 480, 550, 620, 750, 850]),
            "note": "",
        })

    write_csv("competitor_external.csv", rows, "external")
    print(f"  external/competitor_external.csv: {len(rows)} records")


# ============================================================
# 【EXTERNAL 7】SNSタイムライン (Monthly social metrics)
# ============================================================
def generate_sns_monthly():
    rows = []
    start = datetime(2022, 1, 1)

    for i in range(36):
        dt = start + timedelta(days=i * 30)
        year = dt.year
        mult = 1.0 + (year - 2022) * 0.08  # 年8%成长

        rows.append({
            "month": dt.strftime("%Y-%m"),
            "entity": "cafe 砂古 本店",
            "entity_type": "ours",
            "store_id": "S001",
            "instagram_followers": int(3200 * mult * random.uniform(0.98, 1.02)),
            "instagram_posts": int(820 * mult * random.uniform(0.98, 1.02)),
            "instagram_engagement_rate": round(random.uniform(3.2, 4.5), 2),
            "tabelog_new_reviews": int(18 * mult * random.uniform(0.80, 1.20)),
            "tabelog_rating_trend": round(4.1 + random.uniform(-0.05, 0.15), 1),
            "retty_recommendations": int(580 * mult * random.uniform(0.95, 1.05)),
            "retty_rating_trend": round(4.3 + random.uniform(-0.05, 0.20), 1),
            "google_new_reviews": int(95 * mult * random.uniform(0.85, 1.15)),
            "google_rating_trend": round(4.5 + random.uniform(-0.05, 0.20), 1),
            "total_social_reach": int(35000 * mult * random.uniform(0.95, 1.05)),
        })

    write_csv("sns_monthly.csv", rows, "external")
    print(f"  external/sns_monthly.csv: {len(rows)} records")


# ============================================================
# 【MAIN】
# ============================================================
if __name__ == "__main__":
    print("\n=== cafe 砂古 本店 x M&A デモ用データ生成 ===")
    print(f"出力先: {OUTPUT_DIR}")
    print()
    print("Generating INTERNAL datasets...")
    generate_store()
    generate_financials()
    generate_balance_sheet()
    generate_certifications()
    generate_customers()
    generate_employees()

    print("\nGenerating EXTERNAL datasets...")
    generate_google_maps_reviews()
    generate_google_popular_times()
    generate_tabelog_rating()
    generate_retty_rating()
    generate_instagram_metrics()
    generate_competitor_external()
    generate_sns_monthly()

    print("\nAll datasets generated successfully.")
    print("Total size:")
    for f in sorted(OUTPUT_DIR.glob("*.csv")):
        size_mb = f.stat().st_size / (1024 * 1024)
        print(f"  {f.name}: {size_mb:.2f} MB")
