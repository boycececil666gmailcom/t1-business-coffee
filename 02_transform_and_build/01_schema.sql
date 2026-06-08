-- ============================================================
-- cafe 砂古 本店 M&A分析 — SQL Schema
-- 銀座 並木通り商店街 | 1962年創業自家焙煎老了店
-- ============================================================

-- ============================================================
-- 【INTERNAL TABLES】企业内部数据
-- ============================================================

-- 店舗マスタ
CREATE TABLE int_store (
    store_id     TEXT PRIMARY KEY,
    name         TEXT,
    region       TEXT,
    city         TEXT,
    district     TEXT,
    address      TEXT,
    open_date    TEXT,
    seats        INTEGER,
    floor        TEXT,
    founding_note TEXT,
    specialty    TEXT
);

-- 月次P&L
CREATE TABLE int_financials (
    id                          INTEGER PRIMARY KEY AUTOINCREMENT,
    month                       TEXT,
    year                        INTEGER,
    quarter                     INTEGER,
    store_id                    TEXT,
    revenue                     INTEGER,
    cogs                        INTEGER,
    gross_profit                INTEGER,
    gross_margin_pct            REAL,
    labor_cost                  INTEGER,
    rent_cost                   INTEGER,
    utilities_cost               INTEGER,
    marketing_cost               INTEGER,
    other_expenses              INTEGER,
    total_operating_expenses    INTEGER,
    operating_profit             INTEGER,
    operating_margin_pct        REAL,
    tax_and_interest            INTEGER,
    net_income                  INTEGER,
    net_margin_pct              REAL
);

-- 貸借対照表
CREATE TABLE int_balance_sheet (
    id                              INTEGER PRIMARY KEY AUTOINCREMENT,
    fiscal_year                     INTEGER,
    store_id                        TEXT,
    cash_and_deposits               INTEGER,
    accounts_receivable              INTEGER,
    inventory                       INTEGER,
    prepaid_expenses                INTEGER,
    other_current_assets             INTEGER,
    total_current_assets            INTEGER,
    fixed_assets                    INTEGER,
    intangible_assets                INTEGER,
    total_fixed_assets              INTEGER,
    total_assets                    INTEGER,
    accounts_payable                 INTEGER,
    accrued_expenses                INTEGER,
    short_term_debt                 INTEGER,
    current_liabilities             INTEGER,
    long_term_debt                  INTEGER,
    total_liabilities               INTEGER,
    share_capital                   INTEGER,
    retained_earnings               INTEGER,
    other_equity                     INTEGER,
    total_equity                     INTEGER,
    total_liabilities_and_equity    INTEGER,
    debt_to_equity_ratio            REAL,
    current_ratio                   REAL
);

-- 認定资格
CREATE TABLE int_certifications (
    cert_id       TEXT PRIMARY KEY,
    cert_name     TEXT,
    cert_body     TEXT,
    level         TEXT,
    issue_date    TEXT,
    expiry_date   TEXT,
    holder_name   TEXT,
    holder_role   TEXT,
    store_id      TEXT,
    note          TEXT
);

-- 顧客マスタ
CREATE TABLE int_customers (
    customer_id       TEXT PRIMARY KEY,
    name              TEXT,
    last_name         TEXT,
    first_name        TEXT,
    gender            TEXT,
    rank              TEXT,
    prefecture        TEXT,
    registration_date TEXT,
    last_visit_date   TEXT,
    lifetime_visits   INTEGER,
    lifetime_spent    INTEGER,
    avg_ticket        INTEGER,
    coffee_preference TEXT,
    email             TEXT,
    phone_last4       TEXT
);

-- 従業員マスタ
CREATE TABLE int_employees (
    employee_id   TEXT PRIMARY KEY,
    name          TEXT,
    last_name     TEXT,
    first_name    TEXT,
    gender        TEXT,
    store_id      TEXT,
    role          TEXT,
    hire_date     TEXT,
    monthly_salary INTEGER,
    hourly_wage   INTEGER,
    is_active     INTEGER,
    skills_score  INTEGER,
    coffee_cert   TEXT
);

-- ============================================================
-- 【EXTERNAL TABLES】企业外部数据 (競合比较)
-- ============================================================

-- Google Maps レビュー
CREATE TABLE ext_google_maps (
    review_id       TEXT PRIMARY KEY,
    source          TEXT,
    entity          TEXT,
    entity_type     TEXT,
    store_id        TEXT,
    competitor_id   TEXT,
    date            TEXT,
    rating          INTEGER,
    text            TEXT,
    nps_type        TEXT,
    helpful_count   INTEGER
);

-- Popular Times
CREATE TABLE ext_popular_times (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    entity               TEXT,
    entity_type          TEXT,
    store_id             TEXT,
    competitor_id         TEXT,
    chain                TEXT,
    source               TEXT,
    hour                 INTEGER,
    estimated_visitors   INTEGER,
    popularity_pct       INTEGER
);

-- 食べログ
CREATE TABLE ext_tabelog (
    entity               TEXT,
    entity_type          TEXT,
    store_id             TEXT,
    competitor_id         TEXT,
    source               TEXT,
    rating               REAL,
    review_count        INTEGER,
    rank_percentile      INTEGER,
    早起き_score          REAL,
    份量_score            REAL,
    CP_score              REAL,
    drive_score           REAL,
    dinner_budget         INTEGER,
    lunch_budget          INTEGER,
    note                 TEXT
);

-- Retty
CREATE TABLE ext_retty (
    entity                   TEXT,
    entity_type              TEXT,
    store_id                 TEXT,
    competitor_id             TEXT,
    source                   TEXT,
    rating                   REAL,
    total_recommendations     INTEGER,
    five_star                INTEGER,
    four_star                INTEGER,
    three_star               INTEGER,
    two_star                 INTEGER,
    one_star                 INTEGER,
    recommendation_rate      REAL,
    note                     TEXT
);

-- Instagram
CREATE TABLE ext_instagram (
    entity               TEXT,
    entity_type          TEXT,
    store_id             TEXT,
    competitor_id         TEXT,
    source               TEXT,
    followers            INTEGER,
    following            INTEGER,
    posts                INTEGER,
    avg_likes            INTEGER,
    avg_comments         INTEGER,
    engagement_rate      REAL,
    stories_per_week     INTEGER,
    reels_avg_views      INTEGER,
    hashtag_reach        INTEGER,
    top_hashtags         TEXT,
    note                 TEXT
);

-- 競合横断比較
CREATE TABLE ext_competitors (
    entity                   TEXT,
    entity_type              TEXT,
    store_id                 TEXT,
    competitor_id             TEXT,
    chain                    TEXT,
    distance_m               INTEGER,
    rating_google_maps        REAL,
    reviews_google_maps       INTEGER,
    rating_tabelog           REAL,
    reviews_tabelog          INTEGER,
    rating_retty             REAL,
    recommendations_retty    INTEGER,
    followers_instagram      INTEGER,
    avg_daily_traffic        INTEGER,
    specialty_type           TEXT,
    established              INTEGER,
    seats                    INTEGER,
    avg_ticket               INTEGER,
    note                     TEXT
);

-- SNS月次
CREATE TABLE ext_sns_monthly (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    month                 TEXT,
    entity                TEXT,
    entity_type           TEXT,
    store_id              TEXT,
    instagram_followers   INTEGER,
    instagram_posts       INTEGER,
    instagram_engagement_rate REAL,
    tabelog_new_reviews  INTEGER,
    tabelog_rating_trend REAL,
    retty_recommendations INTEGER,
    retty_rating_trend   REAL,
    google_new_reviews    INTEGER,
    google_rating_trend  REAL,
    total_social_reach    INTEGER
);

-- ============================================================
-- 【ANALYTICAL VIEWS】
-- ============================================================

-- 月次P&Lトレンド
CREATE VIEW v_monthly_financials AS
SELECT
    f.month, f.year, f.quarter,
    f.revenue, f.gross_profit, f.gross_margin_pct,
    f.operating_profit, f.operating_margin_pct,
    f.net_income, f.net_margin_pct,
    f.total_operating_expenses, f.labor_cost, f.rent_cost,
    LAG(f.revenue) OVER (ORDER BY f.year, f.month) AS prev_revenue,
    ROUND((f.revenue - LAG(f.revenue) OVER (ORDER BY f.year, f.month)) /
          NULLIF(LAG(f.revenue) OVER (ORDER BY f.year, f.month), 0) * 100, 2)
        AS mom_growth_pct
FROM int_financials f;

-- 年度別財務サマリー
CREATE VIEW v_financial_summary AS
SELECT
    f.year,
    SUM(f.revenue)                    AS annual_revenue,
    SUM(f.gross_profit)               AS annual_gross_profit,
    ROUND(SUM(f.gross_profit) * 1.0 / SUM(f.revenue) * 100, 2) AS gross_margin_pct,
    SUM(f.operating_profit)            AS annual_operating_profit,
    ROUND(SUM(f.operating_profit) * 1.0 / SUM(f.revenue) * 100, 2) AS operating_margin_pct,
    SUM(f.net_income)                 AS annual_net_income,
    ROUND(SUM(f.net_income) * 1.0 / SUM(f.revenue) * 100, 2) AS net_margin_pct,
    SUM(f.labor_cost)                 AS annual_labor,
    SUM(f.rent_cost)                  AS annual_rent,
    LAG(SUM(f.revenue)) OVER (ORDER BY f.year) AS prev_revenue,
    ROUND((SUM(f.revenue) - LAG(SUM(f.revenue)) OVER (ORDER BY f.year)) /
          NULLIF(LAG(SUM(f.revenue)) OVER (ORDER BY f.year), 0) * 100, 2) AS yoy_growth_pct
FROM int_financials f
GROUP BY f.year;

-- 貸借対照表3期比較
CREATE VIEW v_balance_sheet_trend AS
SELECT
    b.fiscal_year, b.total_assets, b.total_liabilities, b.total_equity,
    b.debt_to_equity_ratio, b.current_ratio,
    b.cash_and_deposits, b.inventory, b.fixed_assets,
    b.short_term_debt, b.long_term_debt, b.retained_earnings,
    LAG(b.total_equity) OVER (ORDER BY b.fiscal_year) AS prev_equity,
    ROUND((b.total_equity - LAG(b.total_equity) OVER (ORDER BY b.fiscal_year)) /
          NULLIF(LAG(b.total_equity) OVER (ORDER BY b.fiscal_year), 0) * 100, 2)
        AS equity_growth_pct
FROM int_balance_sheet b;

-- 認定资格サマリー
CREATE VIEW v_certification_summary AS
SELECT
    c.cert_body, c.level,
    COUNT(*) AS cert_count,
    GROUP_CONCAT(c.holder_name, ', ') AS holders
FROM int_certifications c
GROUP BY c.cert_body, c.level;

-- 顧客分层LTV
CREATE VIEW v_customer_segment AS
SELECT
    c.rank,
    COUNT(DISTINCT c.customer_id)  AS customer_count,
    AVG(c.lifetime_spent)          AS avg_ltv,
    AVG(c.avg_ticket)             AS avg_ticket,
    AVG(c.lifetime_visits)         AS avg_visits,
    SUM(c.lifetime_spent)         AS total_ltv
FROM int_customers c
GROUP BY c.rank;

-- Google Maps: 当社 vs 競合
CREATE VIEW v_google_competitor_avg AS
SELECT
    g.entity_type,
    COUNT(*) AS review_count,
    AVG(g.rating) AS avg_rating,
    SUM(CASE WHEN g.nps_type = 'Promoter'  THEN 1 ELSE 0 END) AS promoters,
    SUM(CASE WHEN g.nps_type = 'Detractor' THEN 1 ELSE 0 END) AS detractors,
    ROUND((SUM(CASE WHEN g.nps_type = 'Promoter'  THEN 1 ELSE 0 END) -
           SUM(CASE WHEN g.nps_type = 'Detractor' THEN 1 ELSE 0 END)) * 100.0 /
           NULLIF(COUNT(*), 0), 2) AS nps_score
FROM ext_google_maps g
GROUP BY g.entity_type;

-- SNS平台別 rating 横並び
CREATE VIEW v_platform_rating_summary AS
SELECT
    e.entity, e.entity_type,
    e.rating_google_maps, e.rating_tabelog, e.rating_retty,
    ROUND((e.rating_google_maps + e.rating_tabelog + e.rating_retty) / 3.0, 2)
        AS composite_rating,
    e.reviews_google_maps + e.reviews_tabelog + e.recommendations_retty
        AS total_external_reviews,
    e.followers_instagram, e.avg_daily_traffic
FROM ext_competitors e;

-- Popular Times: 当社 vs 競合
CREATE VIEW v_traffic_comparison AS
SELECT
    p.entity, p.entity_type, p.chain,
    ROUND(AVG(p.estimated_visitors), 0) AS avg_hourly_visitors,
    ROUND(AVG(p.popularity_pct), 0)      AS avg_popularity_pct
FROM ext_popular_times p
GROUP BY p.entity, p.entity_type, p.chain;
