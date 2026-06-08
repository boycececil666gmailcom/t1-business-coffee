-- ============================================================
-- cafe 砂古 本店 M&A分析 — ビジネス分析クエリ集
-- 銀座 並木通り商店街 | 1962年創業自家焙煎老了店
-- ============================================================

-- ============================================================
-- 【BLOCK A: 内部データ — 財務・実績分析】
-- ============================================================

-- META: prefix=01_monthly_financials|description=月次P&Lトレンド
SELECT
    f.month,
    f.year,
    f.revenue / 1000                           AS revenue_k,
    f.gross_profit / 1000                      AS gp_k,
    f.gross_margin_pct,
    f.operating_profit / 1000                  AS op_profit_k,
    f.operating_margin_pct,
    f.net_income / 1000                        AS net_income_k,
    f.net_margin_pct,
    f.labor_cost / 1000                        AS labor_k,
    f.rent_cost / 1000                         AS rent_k,
    f.mom_growth_pct
FROM v_monthly_financials f
ORDER BY f.year, f.month;

-- META: prefix=02_annual_financial_summary|description=年度別財務サマリー
SELECT
    f.year,
    f.annual_revenue / 1000000.0               AS rev_M,
    f.annual_gross_profit / 1000000.0          AS gp_M,
    f.gross_margin_pct,
    f.annual_operating_profit / 1000000.0       AS op_profit_M,
    f.operating_margin_pct,
    f.annual_net_income / 1000000.0             AS net_income_M,
    f.net_margin_pct,
    f.yoy_growth_pct                           AS yoy_growth,
    f.annual_labor / 1000000.0                AS labor_M,
    f.annual_rent / 1000000.0                 AS rent_M
FROM v_financial_summary f
ORDER BY f.year;

-- META: prefix=03_cost_structure|description=費用構造分析
SELECT
    'labor_cost'     AS cost_type, ROUND(AVG(f.labor_cost) / 1000, 0) AS avg_monthly_k
FROM int_financials f
UNION ALL
SELECT 'rent_cost',      ROUND(AVG(f.rent_cost) / 1000, 0) FROM int_financials f
UNION ALL
SELECT 'utilities_cost', ROUND(AVG(f.utilities_cost) / 1000, 0) FROM int_financials f
UNION ALL
SELECT 'marketing_cost', ROUND(AVG(f.marketing_cost) / 1000, 0) FROM int_financials f
UNION ALL
SELECT 'other_expenses', ROUND(AVG(f.other_expenses) / 1000, 0) FROM int_financials f
ORDER BY avg_monthly_k DESC;

-- META: prefix=04_balance_sheet_trend|description=貸借対照表3期比較
SELECT
    b.fiscal_year,
    b.total_assets / 1000000.0                AS assets_M,
    b.total_liabilities / 1000000.0           AS liabilities_M,
    b.total_equity / 1000000.0                AS equity_M,
    b.debt_to_equity_ratio,
    b.current_ratio,
    b.cash_and_deposits / 1000000.0           AS cash_M,
    b.short_term_debt / 1000000.0             AS std_M,
    b.long_term_debt / 1000000.0              AS ltd_M,
    b.retained_earnings / 1000000.0           AS retained_M,
    b.equity_growth_pct
FROM v_balance_sheet_trend b
ORDER BY b.fiscal_year;

-- META: prefix=05_certifications|description=認定资格一览
SELECT
    c.cert_id,
    c.cert_name,
    c.cert_body,
    c.level,
    c.holder_name,
    c.holder_role,
    c.issue_date,
    c.expiry_date,
    CASE
        WHEN c.expiry_date <= '2025-12-31' THEN '要更新'
        ELSE '有効'
    END AS status,
    c.note
FROM int_certifications c
ORDER BY c.level DESC, c.expiry_date;

-- META: prefix=06_certification_summary|description=認定资格汇总
SELECT
    cs.cert_body,
    cs.level,
    cs.cert_count,
    cs.holders,
    CASE cs.level
        WHEN 'Expert'      THEN 5
        WHEN 'Professional' THEN 4
        WHEN 'Gold'        THEN 4
        WHEN 'Silver'      THEN 3
        WHEN 'Bronze'      THEN 2
        WHEN 'Intermediate' THEN 2
        ELSE 1
    END AS cert_value_score
FROM v_certification_summary cs
ORDER BY cert_value_score DESC;

-- META: prefix=07_customer_segment|description=顧客分层LTV
SELECT
    c.rank,
    c.customer_count,
    c.avg_ltv / 1000                          AS avg_ltv_k,
    c.avg_ticket,
    c.avg_visits,
    c.total_ltv / 1000000.0                   AS total_ltv_M,
    CASE c.rank
        WHEN 'Platinum' THEN 'VIP・リピート高频客'
        WHEN 'Gold'     THEN '高价值客'
        WHEN 'Silver'   THEN '中价值客'
        ELSE                '一般客'
    END AS segment_desc
FROM v_customer_segment c
ORDER BY c.avg_ltv DESC;

-- META: prefix=08_break_even|description=損益分岐点分析
SELECT
    f.year,
    ROUND(AVG(f.revenue))                     AS avg_monthly_rev,
    ROUND(AVG(f.total_operating_expenses))    AS avg_monthly_opex,
    ROUND(AVG(f.labor_cost + f.rent_cost))    AS avg_monthly_fixed_cost,
    ROUND(AVG(f.operating_profit))            AS avg_monthly_op_profit,
    CASE
        WHEN AVG(f.operating_profit) > 0 THEN '黒字継続'
        ELSE '赤字'
    END AS profit_status,
    -- Break-even revenue: fixed_cost / (1 - variable_cost_ratio)
    -- Approximate: labor+rent = fixed, rest = variable
    ROUND(AVG(f.labor_cost + f.rent_cost) /
          (1 - (AVG(f.cogs + f.utilities_cost + f.marketing_cost + f.other_expenses) /
                NULLIF(AVG(f.revenue), 0)))) AS break_even_revenue
FROM int_financials f
GROUP BY f.year
ORDER BY f.year;

-- ============================================================
-- 【BLOCK B: 外部データ — 競合比較分析】
-- ============================================================

-- META: prefix=09_google_rating_comparison|description=Google Maps Rating/NPS 比較
SELECT
    entity_type,
    COUNT(*)                          AS total_reviews,
    ROUND(AVG(CAST(rating AS REAL)), 2) AS avg_rating,
    SUM(CASE WHEN CAST(rating AS INTEGER) = 5 THEN 1 ELSE 0 END) AS five_star,
    SUM(CASE WHEN CAST(rating AS INTEGER) = 4 THEN 1 ELSE 0 END) AS four_star,
    SUM(CASE WHEN CAST(rating AS INTEGER) <= 3 THEN 1 ELSE 0 END) AS below_three,
    ROUND(AVG(CAST(rating AS REAL)) * 20, 0) AS rating_out_of_100,
    ROUND((SUM(CASE WHEN nps_type = 'Promoter' THEN 1 ELSE 0 END) -
           SUM(CASE WHEN nps_type = 'Detractor' THEN 1 ELSE 0 END)) * 100.0 /
           NULLIF(COUNT(*), 0), 1) AS nps_score
FROM ext_google_maps
GROUP BY entity_type;

-- META: prefix=10_google_detail_comparison|description=Google Maps 全店詳細比較
SELECT
    entity,
    entity_type,
    CAST(rating AS INTEGER) AS rating,
    COUNT(*) AS review_count,
    SUM(CASE WHEN nps_type = 'Promoter' THEN 1 ELSE 0 END) AS promoters,
    SUM(CASE WHEN nps_type = 'Detractor' THEN 1 ELSE 0 END) AS detractors,
    ROUND((SUM(CASE WHEN nps_type = 'Promoter' THEN 1 ELSE 0 END) -
           SUM(CASE WHEN nps_type = 'Detractor' THEN 1 ELSE 0 END)) * 100.0 /
           NULLIF(COUNT(*), 0), 1) AS nps_score,
    ROUND(SUM(CASE WHEN nps_type = 'Promoter' THEN 1 ELSE 0 END) * 100.0 /
           NULLIF(COUNT(*), 0), 1) AS promoter_pct,
    ROUND(SUM(CASE WHEN nps_type = 'Detractor' THEN 1 ELSE 0 END) * 100.0 /
           NULLIF(COUNT(*), 0), 1) AS detractor_pct,
    CASE
        WHEN CAST(rating AS INTEGER) >= 4.5 THEN '★★★★★ 最高評価'
        WHEN CAST(rating AS INTEGER) >= 4.0 THEN '★★★★  高評価'
        WHEN CAST(rating AS INTEGER) >= 3.5 THEN '★★★    平均的'
        ELSE '★★      低い'
    END AS rating_grade
FROM ext_google_maps
GROUP BY entity, entity_type, rating
ORDER BY rating DESC;

-- META: prefix=11_tabelog_comparison|description=食べログ比較
SELECT
    t.entity,
    t.entity_type,
    t.rating,
    t.review_count,
    t.rank_percentile,
    t.早起き_score,
    t.CP_score,
    CASE
        WHEN t.rating >= 4.0 THEN '★★★★ 上位店'
        WHEN t.rating >= 3.5 THEN '★★★   平均'
        ELSE                        '★★     改善余地'
    END AS tabelog_grade
FROM ext_tabelog t
ORDER BY t.rating DESC;

-- META: prefix=12_retty_comparison|description=Retty比較
SELECT
    r.entity,
    r.entity_type,
    r.rating,
    r.total_recommendations,
    r.recommendation_rate,
    r.five_star,
    r.four_star,
    r.three_star,
    ROUND(r.five_star * 100.0 / NULLIF(r.total_recommendations, 0), 1) AS five_star_pct
FROM ext_retty r
ORDER BY r.rating DESC;

-- META: prefix=13_instagram_comparison|description=Instagram比較
SELECT
    i.entity,
    i.entity_type,
    i.followers,
    i.posts,
    i.avg_likes,
    i.avg_comments,
    i.engagement_rate,
    i.reels_avg_views,
    i.hashtag_reach,
    i.top_hashtags
FROM ext_instagram i
ORDER BY i.followers DESC;

-- META: prefix=14_popular_times_comparison|description=Popular Times 競合比較
SELECT
    p.entity,
    p.entity_type,
    p.chain,
    p.avg_hourly_visitors,
    p.avg_popularity_pct,
    CASE
        WHEN p.entity_type = 'ours' THEN '★ 当社'
        ELSE p.chain
    END AS label
FROM v_traffic_comparison p
ORDER BY p.avg_hourly_visitors DESC;

-- META: prefix=15_popular_times_hourly|description=Popular Times 時間帯別
SELECT
    pt.hour,
    ROUND(MAX(CASE WHEN pt.entity_type = 'ours' THEN pt.estimated_visitors ELSE 0 END), 0) AS ours_hourly,
    ROUND(AVG(CASE WHEN pt.entity_type = 'competitor' THEN pt.estimated_visitors ELSE NULL END), 0)
        AS comp_avg_hourly,
    ROUND(MAX(CASE WHEN pt.entity_type = 'ours' THEN pt.estimated_visitors ELSE 0 END) -
          AVG(CASE WHEN pt.entity_type = 'competitor' THEN pt.estimated_visitors ELSE NULL END), 0)
        AS advantage
FROM ext_popular_times pt
GROUP BY pt.hour
ORDER BY pt.hour;

-- ============================================================
-- 【BLOCK C: M&A バリュエーション】
-- ============================================================

-- META: prefix=16_ma_valuation|description=M&Aバリュエーション
WITH annual AS (
    SELECT
        f.year,
        SUM(f.revenue)     AS annual_revenue,
        SUM(f.gross_profit) AS annual_gp,
        SUM(f.operating_profit) AS annual_op_profit,
        SUM(f.net_income)  AS annual_net_income
    FROM int_financials f
    GROUP BY f.year
),
bs_latest AS (
    SELECT * FROM int_balance_sheet ORDER BY fiscal_year DESC LIMIT 1
)
SELECT
    a.year,
    a.annual_revenue / 1000000.0           AS revenue_M,
    a.annual_gp / 1000000.0               AS gp_M,
    a.annual_op_profit / 1000000.0         AS op_profit_M,
    ROUND(a.annual_op_profit * 1.0 / NULLIF(a.annual_revenue, 0) * 100, 2) AS op_margin_pct,
    -- Method 1: EV/Revenue multiples (coffee shop: 0.8x~1.5x)
    ROUND(a.annual_revenue * 0.8 / 1000000.0, 2)  AS ev_low_08x_M,
    ROUND(a.annual_revenue * 1.5 / 1000000.0, 2)  AS ev_high_15x_M,
    -- Method 2: EV/EBITDA (specialty coffee premium +0.2x~0.3x)
    ROUND(a.annual_revenue * 1.0 / 1000000.0, 2)  AS ev_baseline_10x_M,
    -- Method 3: DCF (WACC 8%, terminal growth 2%)
    ROUND(a.annual_op_profit / (0.08 - 0.02), 0) / 1000000.0 AS dcf_value_M,
    -- Method 4: PBR-based (net asset value from BS)
    b.total_equity / 1000000.0             AS book_equity_M,
    -- 当社特色プレミアム
    CASE WHEN a.year = 2024
         THEN ROUND(a.annual_revenue * 1.3 / 1000000.0, 2)
         ELSE NULL
    END AS premium_val_13x_M
FROM annual a
CROSS JOIN bs_latest b
ORDER BY a.year;

-- META: prefix=17_competitor_valuation_notes|description=競合比較バリュエーションノート
WITH our_fin AS (
    SELECT
        SUM(f.revenue) AS total_revenue,
        SUM(f.net_income) AS total_net_income,
        SUM(f.operating_profit) AS total_op_profit
    FROM int_financials f WHERE f.year = 2024
),
our_ext AS (
    SELECT
        rating_google_maps,
        reviews_google_maps,
        avg_daily_traffic
    FROM ext_competitors WHERE entity_type = 'ours'
),
comp_avg AS (
    SELECT
        ROUND(AVG(rating_google_maps), 2) AS comp_avg_rating,
        ROUND(AVG(reviews_google_maps), 0) AS comp_avg_reviews,
        ROUND(AVG(avg_daily_traffic), 0) AS comp_avg_traffic
    FROM ext_competitors WHERE entity_type = 'competitor'
)
SELECT
    of.total_revenue / 1000000.0       AS our_rev_2024_M,
    of.total_net_income / 1000000.0    AS our_net_income_2024_M,
    oe.rating_google_maps               AS our_rating,
    oe.reviews_google_maps              AS our_reviews,
    oe.avg_daily_traffic               AS our_daily_traffic,
    ca.comp_avg_rating                  AS comp_avg_rating,
    ca.comp_avg_reviews                 AS comp_avg_reviews,
    ca.comp_avg_traffic                AS comp_avg_traffic,
    ROUND(oe.rating_google_maps - ca.comp_avg_rating, 2) AS rating_premium,
    ROUND(oe.avg_daily_traffic / NULLIF(ca.comp_avg_traffic, 0) * 100 - 100, 1)
        AS traffic_advantage_pct
FROM our_fin of, our_ext oe, comp_avg ca;

-- META: prefix=18_sns_trend|description=SNS成長トレンド
SELECT
    sm.month,
    sm.instagram_followers,
    sm.instagram_posts,
    sm.instagram_engagement_rate,
    sm.tabelog_rating_trend,
    sm.retty_rating_trend,
    sm.google_rating_trend,
    sm.total_social_reach / 1000        AS reach_k,
    sm.google_new_reviews,
    sm.tabelog_new_reviews,
    sm.retty_recommendations
FROM ext_sns_monthly sm
ORDER BY sm.month;

-- ============================================================
-- 【BLOCK D: リスク分析】
-- ============================================================

-- META: prefix=19_monthly_anomaly|description=月次逸脱検出
WITH monthly AS (
    SELECT
        f.month,
        f.revenue
    FROM int_financials f
),
stats AS (
    SELECT
        AVG(revenue) AS avg_rev,
        AVG(revenue * revenue) - AVG(revenue) * AVG(revenue) AS var_rev
    FROM monthly
)
SELECT
    m.month,
    ROUND(m.revenue / 1000, 0) AS rev_k,
    ROUND(s.avg_rev / 1000, 0) AS avg_rev_k,
    CASE
        WHEN ABS(m.revenue - s.avg_rev) > 2 * SQRT(s.var_rev)
        THEN '⚠ 逸脱'
        ELSE '正常'
    END AS anomaly_flag
FROM monthly m
CROSS JOIN stats s
ORDER BY m.month;

-- META: prefix=20_cert_expiry_risk|description=认定资格有効期限リスク
SELECT
    c.holder_name,
    c.holder_role,
    c.cert_name,
    c.expiry_date,
    CASE
        WHEN c.expiry_date < date('now')            THEN '⚠ 期满'
        WHEN c.expiry_date < date('now', '+90 days')  THEN '⚠ 3个月内期满'
        WHEN c.expiry_date < date('now', '+180 days') THEN '要更新'
        ELSE                                           '有効'
    END AS renewal_status,
    c.note
FROM int_certifications c
ORDER BY c.expiry_date;

-- META: prefix=21_competitor_threat|description=競合脅威度分析
SELECT
    e.entity,
    e.chain,
    e.distance_m,
    e.rating_google_maps,
    e.reviews_google_maps,
    e.avg_daily_traffic,
    CASE
        WHEN e.distance_m < 150 AND e.rating_google_maps >= 4.3
        THEN '🔴 高脅威'
        WHEN e.distance_m < 300 AND e.rating_google_maps >= 4.0
        THEN '🟡 中脅威'
        ELSE '🟢 低脅威'
    END AS threat_level,
    CASE
        WHEN e.chain IN ('Starbucks', 'Doutor')  THEN 'チェーン'
        WHEN e.chain LIKE '%珈琲%'                THEN 'スペシャルティ'
        ELSE '独立系'
    END AS comp_type
FROM ext_competitors e
WHERE e.entity_type = 'competitor'
ORDER BY e.distance_m;
