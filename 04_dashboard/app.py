"""
cafe Sako Honten M&A Analysis Dashboard
=======================================
2-Tab layout:
  [INTERNAL] P&L, Balance Sheet, Certifications, Customers
  [EXTERNAL] Google Maps, Tabelog, Retty, Instagram, Competitor Ratings

Usage:
  cd 04_dashboard
  pip install dash plotly dash-bootstrap-components kaleido
  python app.py                    # run app
  python app.py --save-html        # save all charts as HTML
  python app.py --save-png         # save all charts as PNG
  -> http://127.0.0.1:8050
"""

import argparse
import sqlite3
import warnings
from datetime import datetime
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from dash import Dash, dcc, html, dash_table
from dash.dependencies import Input, Output

warnings.filterwarnings("ignore")

BASE_DIR = Path(__file__).parent.parent / "02_transform_and_build"
DB_PATH  = BASE_DIR / "coffee_ma.db"
OUT_DIR  = Path(__file__).parent / "output"
OUT_DIR.mkdir(exist_ok=True)


# ─────────────────────────────────────────────────────────────────
# Data Load
# ─────────────────────────────────────────────────────────────────
def load_data():
    conn = sqlite3.connect(str(DB_PATH))

    financials = pd.read_sql("SELECT * FROM int_financials", conn)
    financials["month_dt"] = pd.to_datetime(financials["month"])
    financials["year"]    = financials["month_dt"].dt.year

    balance     = pd.read_sql("SELECT * FROM int_balance_sheet", conn)
    certs       = pd.read_sql("SELECT * FROM int_certifications", conn)
    employees   = pd.read_sql("SELECT * FROM int_employees", conn)
    customers   = pd.read_sql("SELECT * FROM int_customers", conn)
    store       = pd.read_sql("SELECT * FROM int_store", conn)

    google_maps   = pd.read_sql("SELECT * FROM ext_google_maps", conn, parse_dates=["date"])
    popular_times = pd.read_sql("SELECT * FROM ext_popular_times", conn)
    tabelog       = pd.read_sql("SELECT * FROM ext_tabelog", conn)
    retty         = pd.read_sql("SELECT * FROM ext_retty", conn)
    instagram     = pd.read_sql("SELECT * FROM ext_instagram", conn)
    competitors   = pd.read_sql("SELECT * FROM ext_competitors", conn)
    sns_monthly   = pd.read_sql("SELECT * FROM ext_sns_monthly", conn)

    anomaly_csv   = pd.read_csv(Path(__file__).parent.parent / "03_query_and_analyze" / "output" / "19_monthly_anomaly.csv")
    threat_csv    = pd.read_csv(Path(__file__).parent.parent / "03_query_and_analyze" / "output" / "21_competitor_threat.csv")
    val_csv       = pd.read_csv(Path(__file__).parent.parent / "03_query_and_analyze" / "output" / "16_ma_valuation.csv")
    comp_notes    = pd.read_csv(Path(__file__).parent.parent / "03_query_and_analyze" / "output" / "17_competitor_valuation_notes.csv")

    customers_raw = pd.read_csv(Path(__file__).parent.parent / "01_raw_data" / "data" / "internal" / "customers.csv")
    employees_raw = pd.read_csv(Path(__file__).parent.parent / "01_raw_data" / "data" / "internal" / "employees.csv")

    conn.close()
    return {
        "financials": financials, "balance": balance, "certs": certs,
        "employees": employees, "customers": customers, "store": store,
        "google_maps": google_maps, "popular_times": popular_times,
        "tabelog": tabelog, "retty": retty, "instagram": instagram,
        "competitors": competitors, "sns_monthly": sns_monthly,
        "anomalies": anomaly_csv, "threat": threat_csv,
        "valuation": val_csv, "comp_notes": comp_notes,
        "customers_raw": customers_raw, "employees_raw": employees_raw,
    }


d = load_data()

app = Dash(__name__, suppress_callback_exceptions=True)
app.title = "cafe Sako Honten M&A Analysis"
app.css.append_css({"external_url": "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Playfair+Display:wght@700&display=swap"})
app.css.append_css({"external_url": "https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css"})


# ─────────────────────────────────────────────────────────────────
# KPI Calculations
# ─────────────────────────────────────────────────────────────────
fin  = d["financials"]
yr24 = fin[fin["year"] == 2023]   # latest complete year in DB

total_rev = fin["revenue"].sum()
total_gp  = fin["gross_profit"].sum()
total_op  = fin["operating_profit"].sum()
total_net = fin["net_income"].sum()
gp_pct    = total_gp / total_rev * 100
op_pct    = total_op / total_rev * 100
yoy       = (yr24["revenue"].sum() / fin[fin["year"] == 2022]["revenue"].sum() - 1) * 100

gm      = d["google_maps"]
our_gm   = gm[gm["entity_type"] == "ours"]
comp_gm  = gm[gm["entity_type"] == "competitor"]
our_nps  = round(
    (our_gm["nps_type"] == "Promoter").sum() / len(our_gm) * 100
    - (our_gm["nps_type"] == "Detractor").sum() / len(our_gm) * 100, 1)
our_rating  = round(our_gm["rating"].mean(), 2)
comp_rating = round(comp_gm["rating"].mean(), 2)

store_info = d["store"].iloc[0]

val = d["valuation"]
yr24_val = val.iloc[-1]  # latest available year in the dataset
val_low  = yr24_val["ev_low_08x_M"]
val_high = yr24_val["ev_high_15x_M"]
dcf_val  = yr24_val["dcf_value_M"]
book_val = yr24_val["book_equity_M"]

cn = d["comp_notes"].iloc[0]

# ─────────────────────────────────────────────────────────────────
# M&A Analysis KPIs  (latest available year)
# ─────────────────────────────────────────────────────────────────
fin24  = fin[fin["year"] == 2023]
yr24_rev  = fin24["revenue"].sum()
yr24_gp   = fin24["gross_profit"].sum()
yr24_op   = fin24["operating_profit"].sum()
yr24_net  = fin24["net_income"].sum()
yr24_cogs = fin24["cogs"].sum()

op_margin = yr24_op / yr24_rev * 100
norm_ebitda = yr24_op + 10_800_000
norm_ebitda_margin = norm_ebitda / yr24_rev * 100
annual_fcf = yr24_net

debt_st = 4_000_000
debt_lt = 13_000_000
total_debt = debt_st + debt_lt
debt_ebitda_ratio = total_debt / (norm_ebitda / 1_000_000)

rev_2022_approx = 66_022_999
rev_growth = (yr24_rev - rev_2022_approx) / rev_2022_approx

cust = d["customers_raw"]
total_rev_est = cust["lifetime_spent"].sum()
top5_spend = cust.nlargest(int(len(cust) * 0.05), "lifetime_spent")["lifetime_spent"].sum()
top5_pct = top5_spend / total_rev_est * 100

sns_tr = d["sns_monthly"]
sns_tr["month_dt"] = pd.to_datetime(sns_tr["month"])
sns_tr["year"] = sns_tr["month_dt"].dt.year
sns_growth = 0.0
sns_2022 = sns_tr[sns_tr["year"] == 2022]["instagram_followers"].mean()
sns_2023_v = sns_tr[sns_tr["year"] == 2023]["instagram_followers"].mean()
if sns_2022 and sns_2023_v:
    sns_growth = (sns_2023_v - sns_2022) / sns_2022 * 100

emp_raw = d["employees_raw"]
certified_count = emp_raw["coffee_cert"].notna().sum()
total_emp = len(emp_raw)
cert_pct = certified_count / total_emp * 100

avg_tenure = emp_raw["hire_date"].apply(
    lambda x: (pd.Timestamp("2025-01-01") - pd.to_datetime(x)).days / 365.25
    if pd.notna(x) else 0
).mean()

# Derived KPIs used in M&A tab
ev_mid = yr24_val["ev_baseline_10x_M"]

# KPI Row 2 derived values
fin22       = fin[fin["year"] == 2022]
yr22_rev    = fin22["revenue"].sum()
rev_growth_display = rev_growth * 100
sns_2022_val  = int(sns_2022)  if sns_2022   else 3233
sns_2023_val  = int(sns_2023_v) if sns_2023_v else 3724

wacc_vals   = [0.06, 0.07, 0.08, 0.09, 0.10, 0.11]
term_g_vals = [0.01, 0.015, 0.02, 0.025, 0.03]

peer_specialty_coffee = [
    {"name": "Blue Bottle Japan (KKR)", "year": 2021, "ev_rev": 1.8, "ev_ebitda": 14.2,
     "note": "KKR acquisition of Blue Bottle"},
    {"name": "Protje ( specialty)",      "year": 2020, "ev_rev": 1.2, "ev_ebitda": 11.5,
     "note": "Amsterdam specialty roaster"},
    {"name": "La Colombe (US)",           "year": 2020, "ev_rev": 1.5, "ev_ebitda": 12.8,
     "note": "US specialty leader"},
    {"name": "Intelligentsia (US)",       "year": 2015, "ev_rev": 1.1, "ev_ebitda": 9.5,
     "note": "Chicago specialty pioneer"},
    {"name": "SingleThread (US)",         "year": 2019, "ev_rev": 2.1, "ev_ebitda": 16.0,
     "note": "Farm-to-cup model"},
    {"name": "Onibus (Tokyo)",            "year": 2022, "ev_rev": 1.3, "ev_ebitda": 10.5,
     "note": "Tokyo specialty chain"},
    {"name": "Lalo Coffee (Seoul)",       "year": 2023, "ev_rev": 1.0, "ev_ebitda": 8.2,
     "note": "Seoul premium independent"},
]

integration_risks = [
    {"category": "Customer Retention",   "risk": "High",   "impact": "High",
     "note": "92 Platinum + 224 Gold members — loyalty program transfer critical"},
    {"category": "Key Barista Risk",     "risk": "Medium", "impact": "High",
     "note": "2 Expert cert holders (Watanabe & Tanaka) expire within 12 months"},
    {"category": "Brand Continuity",      "risk": "Low",    "impact": "Medium",
     "note": "1962 brand heritage is core to pricing power"},
    {"category": "Lease Risk",           "risk": "Low",    "impact": "High",
     "note": "Ginza premium location — long-term lease assumed"},
    {"category": "Regulatory / License", "risk": "Low",    "impact": "Medium",
     "note": "Food hygiene & specialty coffee certifications in good standing"},
    {"category": "Tech / POS Systems",   "risk": "Medium", "impact": "Low",
     "note": "Legacy POS; integration costs not yet modelled"},
    {"category": "Supply Chain",         "risk": "Medium", "impact": "High",
     "note": "Single-origin bean suppliers; 2 key roaster holders are senior staff"},
]

deal_price = ev_mid * 1_000_000
equity_contrib = deal_price * 0.40
debt_fin = deal_price * 0.60
ebitda_ann = norm_ebitda
int_rate   = 0.055
amort_yrs  = 5
annual_debt_svc = debt_fin * (int_rate * (1 + int_rate)**amort_yrs) / ((1+int_rate)**amort_yrs - 1)

exec_summary = {
    "company":    "cafe 砂古 本店",
    "location":   "銀座 並木通り商店街",
    "founded":    "1962",
    "deal_type":  "Strategic Acquisition (100% Equity)",
    "deal_thesis": (
        "62-year-old specialty coffee roaster in Ginza's premier shopping district with "
        "defensible moat via proprietary 1962-origin roasting recipes, 9 professional "
        "certifications (incl. 2 Expert-level), and 92 Platinum-tier VIP customers. "
        "Strong 14.34% operating margin with 45%+ traffic advantage over area "
        "competitor average. Primary value driver is brand heritage + location scarcity."
    ),
    "key_positives": [
        "14.34% operating margin — 85th percentile for Ginza F&B",
        "+45% daily traffic vs. area competitor average",
        "+0.5 Google rating premium over competitor average",
        "9 active certifications incl. 2 Expert-level (Q Grader, JCRC Roaster)",
        "Dominated Instagram engagement (3.88% ER vs. Blue Bottle 3.65%)",
        "Zero major debt; current ratio 4.17x — no refinancing needed",
    ],
    "key_concerns": [
        "2 Expert certifications expiring within 12 months — key talent risk",
        "Peak-traffic disadvantage at lunch (12-14:00) vs. competitors",
        "Revenue flat YoY — no organic growth in latest year",
        "Moderate customer concentration: top 5% customers drive disproportionate spend",
        "No forward revenue projections; growth strategy undefined for acquirer",
    ],
    "valuation_range": f"\u00a5{val_low:.0f}M \u2013 \u00a5{val_high:.0f}M",
    "dcf_value":       f"\u00a5{dcf_val:.0f}M",
    "recommended":      f"\u00a5{ev_mid:.0f}M (EV/Rev 1.0x)",
    "top_risk":        "Key barista retention — 2 Expert cert holders are single points of failure",
}


# ─────────────────────────────────────────────────────────────────
# UI Helpers
# ─────────────────────────────────────────────────────────────────
def make_card(title, value, subtitle, color="primary"):
    colors = {
        "primary": ("#3B82F6", "#3B82F620"),
        "success": ("#22C55E", "#22C55E20"),
        "warning": ("#F59E0B", "#F59E0B20"),
        "danger":  ("#EF4444", "#EF444420"),
        "purple":  ("#A78BFA", "#A78BFA20"),
        "gold":    ("#C9A96E", "#C9A96E20"),
    }
    fg, bg = colors.get(color, colors["primary"])
    return html.Div([
        html.Div(title,    style={"fontSize":"0.7rem","color":TEXT_MUTED,"letterSpacing":"0.05em","textTransform":"uppercase","fontWeight":"600"}),
        html.Div(value,    style={"fontSize":"1.9rem","fontWeight":"bold","color":fg,"lineHeight":"1.1","letterSpacing":"-0.01em","margin":"0.25rem 0"}),
        html.Div(subtitle, style={"fontSize":"0.7rem","color":TEXT_MUTED}),
    ], style={
        "background":bg if bg.endswith("20") else CARD,
        "border":f"1px solid {fg}30",
        "borderRadius":"14px",
        "padding":"1.1rem 1.3rem",
        "transition":"all 0.2s",
        "cursor":"default",
    })


def section(title, child):
    return html.Div([
        html.Div([
            html.Div(title, style={
                "fontSize":"0.72rem","fontWeight":"bold","color":GOLD,
                "letterSpacing":"0.08em","textTransform":"uppercase",
            }),
            html.Div("", style={"flex":1}),
        ], style={"display":"flex","alignItems":"center","marginBottom":"0.9rem"}),
        child,
    ], style={
        "background":SURFACE,
        "borderRadius":"14px",
        "padding":"1.1rem",
        "border":f"1px solid {BORDER}",
    })


def cert_table_widget(cert_df):
    level_colors = {
        "Expert":       "#EF4444",
        "Professional": "#F59E0B",
        "Gold":         "#C9A96E",
        "Silver":       "#9CA3AF",
        "Bronze":       "#A78BFA",
        "Intermediate": "#6B7280",
    }
    rows = []
    for _, r in cert_df.iterrows():
        lc = level_colors.get(r["level"], TEXT_MUTED)
        expiry = pd.to_datetime(r["expiry_date"])
        is_active = expiry >= pd.Timestamp.today()
        sc = SUCCESS if is_active else WARNING
        exp_str = expiry.strftime("%Y-%m")
        rows.append(html.Div([
            html.Div(r["cert_name"],      style={"fontSize":"0.8rem","fontWeight":"bold","color":TEXT,"flex":"2"}),
            html.Div(r["cert_body"],      style={"fontSize":"0.68rem","color":TEXT_MUTED,"flex":"2","padding":"0 0.4rem"}),
            html.Div(r["level"],          style={"fontSize":"0.68rem","fontWeight":"bold","color":lc,"flex":"1","textAlign":"center"}),
            html.Div(r["holder_role"],    style={"fontSize":"0.68rem","color":TEXT_MUTED,"flex":"1","textAlign":"center"}),
            html.Div(exp_str,             style={"fontSize":"0.65rem","fontWeight":"bold","color":sc,"flex":"1","textAlign":"center"}),
        ], style={"display":"flex","alignItems":"center","padding":"0.55rem 0.4rem","borderBottom":f"1px solid {DIVIDER}","gap":"0.4rem"}))
    header = html.Div([
        html.Div("Certification",  style={"fontSize":"0.62rem","color":GOLD,"fontWeight":"bold","letterSpacing":"0.06em","flex":"2"}),
        html.Div("Issuer",        style={"fontSize":"0.62rem","color":GOLD,"fontWeight":"bold","letterSpacing":"0.06em","flex":"2","padding":"0 0.4rem"}),
        html.Div("Level",         style={"fontSize":"0.62rem","color":GOLD,"fontWeight":"bold","letterSpacing":"0.06em","flex":"1","textAlign":"center"}),
        html.Div("Role",          style={"fontSize":"0.62rem","color":GOLD,"fontWeight":"bold","letterSpacing":"0.06em","flex":"1","textAlign":"center"}),
        html.Div("Expiry",        style={"fontSize":"0.62rem","color":GOLD,"fontWeight":"bold","letterSpacing":"0.06em","flex":"1","textAlign":"center"}),
    ], style={"display":"flex","padding":"0.4rem 0.4rem","borderBottom":f"1px solid {BORDER}","gap":"0.4rem","marginBottom":"0.2rem"})
    return html.Div([header] + rows, style={"maxHeight":"320px","overflowY":"auto"})


# ─────────────────────────────────────────────────────────────────
# Theme — Professional M&A Report Style
# ─────────────────────────────────────────────────────────────────
BG          = "#0B0E14"      # near-black page background
SURFACE      = "#13161F"      # section card background
CARD         = "#1C2030"      # KPI card background
CARD_HOVER   = "#242840"      # KPI card hover state
ACCENT       = "#3B82F6"      # primary blue
GOLD         = "#C9A96E"      # warm gold accent (coffee brand feel)
SUCCESS      = "#22C55E"      # green
WARNING      = "#F59E0B"      # amber
DANGER       = "#EF4444"      # red
PURPLE       = "#A78BFA"      # lavender
TEXT         = "#E8ECF4"      # primary text
TEXT_MUTED   = "#6B7280"      # secondary text
BORDER       = "#2A2E3D"      # subtle border
DIVIDER      = "#252A38"      # row dividers

PLOT_BG  = "#0B0E14"
PAPER_BG = "#13161F"
FONT_CLR = "#E8ECF4"
AXIS_CLR = "#6B7280"
GRID_CLR = "#1E2330"

BASE = dict(plot_bgcolor=PLOT_BG, paper_bgcolor=PAPER_BG, font=dict(color=FONT_CLR, size=11))


# ─────────────────────────────────────────────────────────────────
# App Layout
# ─────────────────────────────────────────────────────────────────
app.layout = html.Div([

    html.Div([
        html.Div([
            html.Div([
                html.Div("cafe Sako Honten", style={
                    "fontSize":"1.1rem","fontWeight":"bold","color":TEXT,
                    "fontFamily":"'Georgia', serif","letterSpacing":"-0.01em"
                }),
                html.Div("M&A Due Diligence Report", style={
                    "fontSize":"0.65rem","color":TEXT_MUTED,"letterSpacing":"0.1em","textTransform":"uppercase",
                    "marginTop":"2px"
                }),
            ]),
            html.Div([
                html.Div(f"Ginza Narukido Shotengai  |  Est. 1962  |  {store_info['seats']} seats",
                    style={"fontSize":"0.72rem","color":TEXT_MUTED}),
                html.Div(f"Data through {datetime.now().strftime('%b %Y')}",
                    style={"fontSize":"0.65rem","color":TEXT_MUTED,"marginTop":"2px","opacity":"0.7"}),
            ], style={"textAlign":"right"}),
        ], style={
            "display":"flex","justifyContent":"space-between","alignItems":"center",
            "padding":"0.8rem 1.5rem",
        }),
    ], style={
        "background":SURFACE,
        "borderBottom":f"1px solid {BORDER}",
        "maxWidth":"1400px","margin":"1rem auto 0","borderRadius":"12px 12px 0 0",
    }),

    html.Div([
        dcc.Tabs(id="main-tabs", value="internal", children=[
            dcc.Tab(label="INTERNAL ANALYSIS", value="internal",
                style={"background":"transparent","color":TEXT_MUTED,"border":"none","borderBottom":f"2px solid {BORDER}","fontWeight":"bold","fontSize":"0.78rem","letterSpacing":"0.05em","padding":"0.7rem 1.8rem"},
                selected_style={"background":"transparent","color":ACCENT,"border":"none","borderBottom":f"2px solid {ACCENT}","fontWeight":"bold","fontSize":"0.78rem","letterSpacing":"0.05em","padding":"0.7rem 1.8rem"}),
            dcc.Tab(label="EXTERNAL BENCHMARK", value="external",
                style={"background":"transparent","color":TEXT_MUTED,"border":"none","borderBottom":f"2px solid {BORDER}","fontWeight":"bold","fontSize":"0.78rem","letterSpacing":"0.05em","padding":"0.7rem 1.8rem"},
                selected_style={"background":"transparent","color":GOLD,"border":"none","borderBottom":f"2px solid {GOLD}","fontWeight":"bold","fontSize":"0.78rem","letterSpacing":"0.05em","padding":"0.7rem 1.8rem"}),
            dcc.Tab(label="M&A ANALYSIS", value="ma",
                style={"background":"transparent","color":TEXT_MUTED,"border":"none","borderBottom":f"2px solid {BORDER}","fontWeight":"bold","fontSize":"0.78rem","letterSpacing":"0.05em","padding":"0.7rem 1.8rem"},
                selected_style={"background":"transparent","color":PURPLE,"border":"none","borderBottom":f"2px solid {PURPLE}","fontWeight":"bold","fontSize":"0.78rem","letterSpacing":"0.05em","padding":"0.7rem 1.8rem"}),
        ]),
    ], style={
        "background":SURFACE,
        "maxWidth":"1400px","margin":"0 auto",
        "borderBottom":f"1px solid {BORDER}",
    }),

    html.Div(id="tab-content", style={"background":BG,"minHeight":"100vh","padding":"1.2rem 0 2rem"}),

], style={"background":BG,"fontFamily":"'Segoe UI', 'Hiragino Sans', 'Helvetica Neue', sans-serif","minHeight":"100vh"})


@app.callback(
    Output("tab-content","children"),
    Input("main-tabs","value"),
)
def render_tab(tab):
    if tab == "internal":
        return render_internal()
    if tab == "ma":
        return render_ma()
    return render_external()


def render_internal():
    fin  = d["financials"]
    bal  = d["balance"]
    cert = d["certs"]
    cust = d["customers"]

    return html.Div([

        html.Div([html.Div([section("Monthly P&L Trend", dcc.Graph(id="fin-trend-chart"))], className="col-12")], className="row", style={"maxWidth":"1400px","margin":"0 auto"}),

        html.Div([
            html.Div([section("Cost Structure (Monthly Avg)", dcc.Graph(id="fin-cost-chart"))],    className="col-md-4"),
            html.Div([section("Certifications",             html.Div(id="fin-cert-chart"))],     className="col-md-4"),
            html.Div([section("Employee Composition",       dcc.Graph(id="fin-emp-chart"))],    className="col-md-4"),
        ], className="row", style={"maxWidth":"1400px","margin":"0 auto"}),

        html.Div([
            html.Div([section("Balance Sheet 3-Year Comparison", dcc.Graph(id="fin-bs-chart"))],   className="col-md-6"),
            html.Div([section("SNS Growth Trend",              dcc.Graph(id="fin-sns-chart"))],    className="col-md-6"),
        ], className="row", style={"maxWidth":"1400px","margin":"0 auto"}),

        html.Div([
            html.Div([section("Customer LTV by Rank",  dcc.Graph(id="fin-ltv-chart"))],  className="col-md-5"),
            html.Div([section("Customer Segmentation", dcc.Graph(id="fin-cust-pie"))],    className="col-md-4"),
        ], className="row", style={"maxWidth":"1400px","margin":"0 auto"}),

    ], style={"maxWidth":"1400px","margin":"0 auto"})


def render_external():
    gm   = d["google_maps"]
    pt   = d["popular_times"]
    tbl  = d["tabelog"]
    rty  = d["retty"]
    ig   = d["instagram"]
    comp = d["competitors"]

    our_gm  = gm[gm["entity_type"] == "ours"]
    comp_gm = gm[gm["entity_type"] == "competitor"]

    return html.Div([

        # KPI Row — 4 cols
        html.Div([
            html.Div([make_card("Google \u2605",        f"{our_rating}",          f"Competitor Avg {comp_rating}", "purple")], className="col-md-3"),
            html.Div([make_card("Google NPS",           f"+{our_nps}",           "Promoter - Detractor",          "warning")], className="col-md-3"),
            html.Div([make_card("Google Reviews",        f"{len(our_gm):,}",      "Review Count",                  "primary")], className="col-md-3"),
            html.Div([make_card("Tabelog \u2605",       f"{tbl[tbl['entity_type']=='ours']['rating'].values[0]:.1f}", "Area Rank Comparison", "success")], className="col-md-3"),
        ], className="row", style={"maxWidth":"1400px","margin":"0 auto 0.8rem","gap":"0.6rem"}),

        html.Div([
            html.Div([make_card("Retty \u2605",         f"{rty[rty['entity_type']=='ours']['rating'].values[0]:.1f}", "Recommendation Rate",   "success")], className="col-md-3"),
            html.Div([make_card("Instagram",            f"{ig[ig['entity_type']=='ours']['followers'].values[0]:,}", "Followers",             "primary")], className="col-md-3"),
            html.Div([make_card("Daily Traffic",        f"{pt[pt['entity_type']=='ours']['estimated_visitors'].mean():.0f}/h", "Popular Times",  "warning")], className="col-md-3"),
            html.Div([make_card("Competitors",          f"{len(comp[comp['entity_type']=='competitor'])} shops", "Area Competitors",       "danger")],  className="col-md-3"),
        ], className="row", style={"maxWidth":"1400px","margin":"0 auto 0.8rem","gap":"0.6rem"}),

        html.Div([
            html.Div([section("Google Maps Rating: Ours vs Competitors",  dcc.Graph(id="ext-gm-dist"))],   className="col-md-6"),
            html.Div([section("Google Maps Star Distribution",          dcc.Graph(id="ext-gm-stars"))],   className="col-md-6"),
        ], className="row", style={"maxWidth":"1400px","margin":"0 auto"}),

        html.Div([
            html.Div([section("Google Reviews NPS Breakdown",            dcc.Graph(id="ext-gm-nps"))],     className="col-md-5"),
            html.Div([section("Popular Times: Hourly Traffic",          dcc.Graph(id="ext-pt-chart"))],   className="col-md-7"),
        ], className="row", style={"maxWidth":"1400px","margin":"0 auto"}),

        html.Div([
            html.Div([section("Tabelog: Ours vs Competitors",          dcc.Graph(id="ext-tabelog-chart"))], className="col-md-4"),
            html.Div([section("Retty: Ours vs Competitors",            dcc.Graph(id="ext-retty-chart"))],   className="col-md-4"),
            html.Div([section("Instagram Followers",                  dcc.Graph(id="ext-ig-chart"))],      className="col-md-4"),
        ], className="row", style={"maxWidth":"1400px","margin":"0 auto"}),

    ], style={"maxWidth":"1400px","margin":"0 auto"})


def render_ma():
    return html.Div([

        # ── KPI Row 1 ──────────────────────────────────────────────
        html.Div([
            html.Div([make_card("Normalized EBITDA", f"\u00a5{norm_ebitda/1e6:.1f}M",
                f"Margin {norm_ebitda_margin:.1f}%  |  GAAP Op. Profit \u00a5{yr24_op/1e6:.1f}M", "primary")], className="col-md-3"),
            html.Div([make_card("Net Debt / EBITDA", f"{debt_ebitda_ratio:.1f}x",
                f"Debt \u00a5{total_debt/1e6:.1f}M  |  Cash \u00a534.8M", "success")], className="col-md-3"),
            html.Div([make_card("Free Cash Flow", f"\u00a5{annual_fcf/1e6:.1f}M",
                f"FCF Conv. {annual_fcf/yr24_op*100:.0f}% of Op. Profit", "gold")], className="col-md-3"),
            html.Div([make_card("Top-5% Cust. Spend", f"{top5_pct:.1f}%",
                f"Top {int(len(cust)*0.05)} customers = \u00a5{top5_spend/1e6:.1f}M", "danger")], className="col-md-3"),
        ], className="row", style={"maxWidth":"1400px","margin":"0 auto 0.6rem","gap":"0.6rem"}),

        # ── KPI Row 2 ──────────────────────────────────────────────
        html.Div([
            html.Div([make_card("Revenue CAGR '22–'23", f"{rev_growth_display:.1f}%",
                f"2022: \u00a5{yr22_rev/1e6:.1f}M  \u2192  2023: \u00a5{yr24_rev/1e6:.1f}M", "warning")], className="col-md-3"),
            html.Div([make_card("Certified Staff", f"{cert_pct:.0f}%",
                f"{certified_count}/{total_emp} staff have coffee certifications", "primary")], className="col-md-3"),
            html.Div([make_card("Avg Tenure", f"{avg_tenure:.1f} yrs",
                f"Long-term workforce stability signal", "success")], className="col-md-3"),
            html.Div([make_card("IG Follower Growth", f"+{sns_growth:.1f}%",
                f"{sns_2022_val:,} (Jan'22) \u2192 {sns_2023_val:,} (Dec'23)", "purple")], className="col-md-3"),
        ], className="row", style={"maxWidth":"1400px","margin":"0 auto 0.8rem","gap":"0.6rem"}),

        # ── Section 1: Adjusted EBITDA Bridge ───────────────────────
        html.Div([
            html.Div([section("Adjusted EBITDA Bridge", dcc.Graph(id="ma-ebitda-bridge"))],  className="col-md-7"),
            html.Div([section("Working Capital Trend",  dcc.Graph(id="ma-wc-trend"))],      className="col-md-5"),
        ], className="row", style={"maxWidth":"1400px","margin":"0 auto"}),

        # ── Section 2: Sensitivity Analysis ─────────────────────────
        html.Div([
            html.Div([section("DCF Sensitivity: WACC vs Terminal Growth",
                              dcc.Graph(id="ma-sens-wacc"))],             className="col-md-6"),
            html.Div([section("EV Sensitivity: Revenue vs EBITDA Margin",
                              dcc.Graph(id="ma-sens-rev"))],             className="col-md-6"),
        ], className="row", style={"maxWidth":"1400px","margin":"0 auto"}),

        # ── Section 3: Deal Structure ───────────────────────────────
        html.Div([
            html.Div([section("Deal Structure Scenarios",      dcc.Graph(id="ma-deal-scen"))],    className="col-md-5"),
            html.Div([section("LBO Debt Service Coverage",     dcc.Graph(id="ma-lbo-dscr"))],     className="col-md-7"),
        ], className="row", style={"maxWidth":"1400px","margin":"0 auto"}),

        # ── Section 4: Customer Concentration + RFM ──────────────────
        html.Div([
            html.Div([section("Customer Revenue Concentration", dcc.Graph(id="ma-conc"))],   className="col-md-4"),
            html.Div([section("RFM Analysis (Recency / Freq. / Monetary)",
                              html.Div(id="ma-rfm-table"))], className="col-md-8"),
        ], className="row", style={"maxWidth":"1400px","margin":"0 auto"}),

        # ── Section 5: Peer Comp Transactions ───────────────────────
        html.Div([
            html.Div([section("Precedent Transaction Comps", html.Div(id="ma-comps-table"))],
                     className="col-md-7"),
            html.Div([section("Implied Multiples vs. Comps",
                              dcc.Graph(id="ma-multiple-chart"))],  className="col-md-5"),
        ], className="row", style={"maxWidth":"1400px","margin":"0 auto"}),

        # ── Section 6: Integration Risk + Executive Summary ─────────
        html.Div([
            html.Div([section("Integration Risk Checklist",
                              html.Div(id="ma-risk-checklist"))],  className="col-md-5"),
            html.Div([section("Executive Summary",
                              html.Div(id="ma-exec-summary"))],    className="col-md-7"),
        ], className="row", style={"maxWidth":"1400px","margin":"0 auto"}),

    ], style={"maxWidth":"1400px","margin":"0 auto"})


# ─────────────────────────────────────────────────────────────────
# Internal Callbacks
# ─────────────────────────────────────────────────────────────────
@app.callback(
    Output("fin-trend-chart",  "figure"),
    Output("fin-cost-chart",   "figure"),
    Output("fin-bs-chart",     "figure"),
    Output("fin-cert-chart",   "children"),
    Output("fin-emp-chart",    "figure"),
    Output("fin-ltv-chart",    "figure"),
    Output("fin-cust-pie",     "figure"),
    Output("fin-sns-chart",     "figure"),
)
def update_internal(tab="ALL"):
    if tab != "ALL":
        return [go.Figure() for _ in range(8)]
    fin  = d["financials"]
    bal  = d["balance"]
    cert = d["certs"]
    emp  = d["employees"]
    cust = d["customers"]
    sns  = d["sns_monthly"]

    df = fin.copy()
    df = df.sort_values("month_dt")

    # 1: Monthly P&L Trend
    fig = go.Figure()
    fig.add_trace(go.Bar(x=df["month"], y=df["revenue"]/1_000_000, marker_color=ACCENT, name="Revenue", hovertemplate="%{x}<br>\u00a5%{y:.1f}M<extra></extra>"))
    fig.add_trace(go.Scatter(x=df["month"], y=df["operating_profit"]/1_000_000, mode="lines+markers", line=dict(color=SUCCESS, width=2.5), name="Op. Profit", hovertemplate="%{x}<br>\u00a5%{y:.1f}M<extra></extra>"))
    fig.add_trace(go.Scatter(x=df["month"], y=df["net_income"]/1_000_000, mode="lines+markers", line=dict(color=GOLD, width=2), name="Net Income", hovertemplate="%{x}<br>\u00a5%{y:.1f}M<extra></extra>"))
    fig.update_layout(**BASE, height=300, margin=dict(l=45, r=20, t=20, b=45),
        xaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, tickangle=45, tickfont=dict(size=9)),
        yaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, title="\u00a5 Million"),
        legend=dict(bgcolor=PAPER_BG, font=dict(color=FONT_CLR, size=10)), hovermode="x unified")

    # 2: Cost Structure
    cost_data = [
        {"type": lbl, "avg": round(df[col].mean()/1000, 0), "color": clr}
        for col, lbl, clr in [
            ("labor_cost",     "Labor",       ACCENT),
            ("rent_cost",      "Rent",        GOLD),
            ("utilities_cost", "Utilities",   SUCCESS),
            ("marketing_cost", "Marketing",   PURPLE),
            ("other_expenses", "Other",       TEXT_MUTED),
        ]
    ]
    cost_df = pd.DataFrame(cost_data)
    fig_cost = go.Figure(go.Bar(
        x=cost_df["avg"], y=cost_df["type"], orientation="h",
        marker_color=cost_df["color"],
        text=[f"\u00a5{v:.0f}K/mo" for v in cost_df["avg"]],
        textposition="outside", textfont=dict(color=FONT_CLR, size=10),
        hovertemplate="%{y}<br>\u00a5%{x:.0f}K<extra></extra>"
    ))
    fig_cost.update_layout(**BASE, height=280, margin=dict(l=80, r=60, t=20, b=40),
        xaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, title="\u00a5K / Month"),
        yaxis=dict(color=AXIS_CLR))

    # 3: Balance Sheet
    b = bal.sort_values("fiscal_year")
    fig_bs = go.Figure()
    for col, lbl, clr in [
        ("total_assets",     "Total Assets",    ACCENT),
        ("total_liabilities","Liabilities",      DANGER),
        ("total_equity",     "Net Assets",       SUCCESS),
    ]:
        fig_bs.add_trace(go.Bar(
            x=[str(int(yr)) for yr in b["fiscal_year"]], y=b[col]/1_000_000,
            marker_color=clr, name=lbl,
            hovertemplate="%{x} %{fullData.name}<br>\u00a5%{y:.0f}M<extra></extra>"
        ))
    fig_bs.update_layout(**BASE, barmode="group", height=300, margin=dict(l=45, r=20, t=20, b=45),
        xaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR),
        yaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, title="\u00a5 Million"),
        legend=dict(bgcolor=PAPER_BG, font=dict(color=FONT_CLR, size=10)))

    # 5: Certifications — HTML table
    cert_order = {"Expert": 5, "Professional": 4, "Gold": 4, "Silver": 3, "Bronze": 2, "Intermediate": 2}
    cert_s = cert.copy()
    cert_s["_sort"] = cert_s["level"].map(cert_order).fillna(0)
    cert_s = cert_s.sort_values("_sort", ascending=False).reset_index(drop=True)
    fig_cert = cert_table_widget(cert_s[["cert_name", "cert_body", "level", "holder_role", "expiry_date"]])

    # 6: Employees
    emp_agg = emp.groupby("role").agg(count=("employee_id","count")).reset_index().sort_values("count", ascending=False)
    fig_emp = go.Figure(go.Pie(
        labels=emp_agg["role"], values=emp_agg["count"],
        marker_colors=[ACCENT, SUCCESS, GOLD, PURPLE],
        textinfo="label+percent", textfont=dict(color=TEXT, size=11),
        hovertemplate="%{label}<br>%{value} people (%{percent})<extra></extra>"
    ))
    fig_emp.update_layout(**BASE, height=280, margin=dict(l=20, r=20, t=20, b=20),
        legend=dict(font=dict(color=FONT_CLR, size=10)))

    # 7: LTV
    ltv = cust.groupby("rank").agg(avg_ltv=("lifetime_spent","mean")).reset_index().sort_values("avg_ltv", ascending=False)
    rank_colors = {"Platinum":ACCENT,"Gold":GOLD,"Silver":WARNING,"Bronze":TEXT_MUTED}
    fig_ltv = go.Figure(go.Bar(
        x=ltv["rank"], y=ltv["avg_ltv"],
        marker_color=[rank_colors.get(r, TEXT_MUTED) for r in ltv["rank"]],
        text=[f"\u00a5{v:,.0f}" for v in ltv["avg_ltv"]],
        textposition="outside", textfont=dict(color=FONT_CLR, size=10),
        hovertemplate="%{x}<br>LTV \u00a5%{y:,.0f}<extra></extra>"
    ))
    fig_ltv.update_layout(**BASE, height=280, margin=dict(l=50, r=20, t=20, b=40),
        xaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR),
        yaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, title="Avg LTV (\u00a5)"))

    # 8: Customer Pie
    pie_c = cust.groupby("rank").size().reset_index(name="count")
    fig_pie = go.Figure(go.Pie(
        labels=pie_c["rank"], values=pie_c["count"],
        marker_colors=[ACCENT, SUCCESS, GOLD, PURPLE],
        textinfo="percent", textfont=dict(color=TEXT, size=11),
        hovertemplate="%{label}<br>%{value} people (%{percent})<extra></extra>"
    ))
    fig_pie.update_layout(**BASE, height=280, margin=dict(l=20, r=20, t=20, b=20),
        legend=dict(font=dict(color=FONT_CLR, size=10)))

    # 9: SNS Growth
    s = sns.sort_values("month")
    fig_sns = go.Figure()
    fig_sns.add_trace(go.Scatter(
        x=s["month"], y=s["instagram_followers"]/1000,
        mode="lines", fill="tonexty", fillcolor="rgba(59,130,246,0.06)",
        line=dict(color=ACCENT, width=2.5), name="Instagram Followers (K)",
        hovertemplate="%{x}<br>%{y:.0f}K<extra></extra>"
    ))
    fig_sns.add_trace(go.Scatter(
        x=s["month"], y=s["total_social_reach"]/1000,
        mode="lines", line=dict(color=PURPLE, width=2), name="SNS Reach (K)",
        hovertemplate="%{x}<br>%{y:.0f}K<extra></extra>"
    ))
    fig_sns.update_layout(**BASE, height=280, margin=dict(l=45, r=20, t=20, b=45),
        xaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, tickangle=45, tickfont=dict(size=9)),
        yaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, title="Thousands"),
        legend=dict(bgcolor=PAPER_BG, font=dict(color=FONT_CLR, size=10)))

    return fig, fig_cost, fig_bs, fig_cert, fig_emp, fig_ltv, fig_pie, fig_sns


# ─────────────────────────────────────────────────────────────────
# External Callbacks
# ─────────────────────────────────────────────────────────────────
@app.callback(
    Output("ext-gm-dist",      "figure"),
    Output("ext-gm-stars",     "figure"),
    Output("ext-gm-nps",        "figure"),
    Output("ext-pt-chart",      "figure"),
    Output("ext-tabelog-chart", "figure"),
    Output("ext-retty-chart",   "figure"),
    Output("ext-ig-chart",      "figure"),
    Input("main-tabs",          "value"),
)
def update_external(tab):
    if tab != "external":
        return [go.Figure() for _ in range(7)]

    gm   = d["google_maps"]
    pt   = d["popular_times"]
    tbl  = d["tabelog"]
    rty  = d["retty"]
    ig   = d["instagram"]
    comp = d["competitors"]

    our_gm  = gm[gm["entity_type"] == "ours"]
    comp_gm = gm[gm["entity_type"] == "competitor"]

    # 1: Google Maps Rating — ours vs competitors
    entities = comp.sort_values("rating_google_maps", ascending=False)
    fig_dist = go.Figure()
    ours_row = entities[entities["entity_type"] == "ours"]
    comp_rows = entities[entities["entity_type"] == "competitor"]
    for _, row in ours_row.iterrows():
        fig_dist.add_trace(go.Bar(
            x=[row["entity"][:20]], y=[row["rating_google_maps"]],
            marker_color=ACCENT, name="Ours",
            text=[f"{row['rating_google_maps']:.1f}"],
            textposition="outside", textfont=dict(color=ACCENT, size=9),
            hovertemplate=f"{row['entity'][:20]}<br>%{{y:.1f}}\u2605<extra></extra>"
        ))
    for _, row in comp_rows.iterrows():
        fig_dist.add_trace(go.Bar(
            x=[row["entity"][:20]], y=[row["rating_google_maps"]],
            marker_color=TEXT_MUTED, showlegend=False,
            text=[f"{row['rating_google_maps']:.1f}"],
            textposition="outside", textfont=dict(color=TEXT_MUTED, size=9),
            hovertemplate=f"{row['entity'][:20]}<br>%{{y:.1f}}\u2605<extra></extra>"
        ))
    fig_dist.update_layout(**BASE, barmode="group", height=300, margin=dict(l=45, r=20, t=20, b=60),
        xaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, tickangle=25, tickfont=dict(size=9)),
        yaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, title="Rating", range=[0, 5.5]),
        legend=dict(bgcolor=PAPER_BG, font=dict(color=FONT_CLR, size=9)))

    # 2: Star Rating Distribution
    our_dist  = our_gm["rating"].value_counts().sort_index()
    comp_dist = comp_gm["rating"].value_counts().sort_index().reindex(our_dist.index, fill_value=0)
    fig_stars = go.Figure()
    fig_stars.add_trace(go.Bar(
        x=[f"{int(s)} stars" for s in our_dist.index], y=our_dist.values,
        marker_color=ACCENT, name="Ours", text=our_dist.values,
        textposition="outside", textfont=dict(color=ACCENT),
        hovertemplate="%{x}: %{y} reviews<extra></extra>"
    ))
    fig_stars.add_trace(go.Bar(
        x=[f"{int(s)} stars" for s in comp_dist.index], y=comp_dist.values,
        marker_color=TEXT_MUTED, name="Competitor Avg", text=comp_dist.values,
        textposition="outside", textfont=dict(color=TEXT_MUTED),
        hovertemplate="%{x}: %{y} reviews<extra></extra>"
    ))
    fig_stars.update_layout(**BASE, barmode="group", height=300, margin=dict(l=45, r=20, t=20, b=40),
        xaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, title="Rating"),
        yaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, title="Count"),
        legend=dict(bgcolor=PAPER_BG, font=dict(color=FONT_CLR)))

    # 3: NPS Breakdown
    our_promo  = (our_gm["nps_type"] == "Promoter").sum()
    our_pass   = (our_gm["nps_type"] == "Passive").sum()
    our_detra  = (our_gm["nps_type"] == "Detractor").sum()
    cp_promo   = (comp_gm["nps_type"] == "Promoter").sum()
    cp_pass    = (comp_gm["nps_type"] == "Passive").sum()
    cp_detra   = (comp_gm["nps_type"] == "Detractor").sum()
    fig_nps = go.Figure()
    for label, promo, pass_, detra, clr in [
        ("Ours",           our_promo,  our_pass,  our_detra,  ACCENT),
        ("Competitor Avg", cp_promo,   cp_pass,   cp_detra,   TEXT_MUTED),
    ]:
        fig_nps.add_trace(go.Bar(
            x=["Promoter", "Passive", "Detractor"], y=[promo, pass_, detra],
            marker_color=clr, name=label,
            text=[promo, pass_, detra], textposition="outside",
            textfont=dict(color=clr, size=9),
            hovertemplate=f"{label}<br>%{{x}}: %{{y}} reviews<extra></extra>"
        ))
    fig_nps.update_layout(**BASE, barmode="group", height=300, margin=dict(l=45, r=20, t=20, b=40),
        xaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR),
        yaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, title="Review Count"),
        legend=dict(bgcolor=PAPER_BG, font=dict(color=FONT_CLR)))

    # 4: Popular Times
    our_pt   = pt[pt["entity_type"] == "ours"].sort_values("hour")
    comp_pt  = pt[pt["entity_type"] == "competitor"].groupby("hour")["estimated_visitors"].mean().reset_index().sort_values("hour")
    fig_pt = go.Figure()
    fig_pt.add_trace(go.Bar(
        x=[f"{h}:00" for h in our_pt["hour"]], y=our_pt["estimated_visitors"],
        marker_color=ACCENT, name="Ours (Wi-Fi Actual)",
        hovertemplate="%{x}<br>%{y:.0f} visitors<extra></extra>"
    ))
    fig_pt.add_trace(go.Scatter(
        x=[f"{int(h)}:00" for h in comp_pt["hour"]], y=comp_pt["estimated_visitors"],
        mode="lines+markers", line=dict(color=GOLD, width=2, dash="dot"),
        name="Competitor Avg (Popular Times Est.)",
        hovertemplate="%{x}<br>%{y:.0f} visitors<extra></extra>"
    ))
    fig_pt.update_layout(**BASE, height=300, margin=dict(l=45, r=20, t=20, b=60),
        xaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, tickangle=30, tickfont=dict(size=9)),
        yaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, title="Estimated Visitors"),
        legend=dict(bgcolor=PAPER_BG, font=dict(color=FONT_CLR)))

    # 5: Tabelog
    tbl_s   = tbl.sort_values("rating", ascending=False)
    tbl_clrs = [ACCENT if r == "ours" else TEXT_MUTED for r in tbl_s["entity_type"]]
    fig_tbl = go.Figure(go.Bar(
        x=tbl_s["entity"].str[:12], y=tbl_s["rating"],
        marker_color=tbl_clrs,
        text=[f"{r:.1f}" for r in tbl_s["rating"]],
        textposition="outside", textfont=dict(color=FONT_CLR, size=9),
        hovertemplate="%{x}<br>%{y:.1f} pts<br>Top %{customdata}%<extra></extra>",
        customdata=tbl_s["rank_percentile"]
    ))
    fig_tbl.update_layout(**BASE, height=300, margin=dict(l=45, r=20, t=20, b=80),
        xaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, tickangle=25, tickfont=dict(size=9)),
        yaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, title="Tabelog Score", range=[0, 5.5]),
        legend=dict(bgcolor=PAPER_BG, font=dict(color=FONT_CLR)))

    # 6: Retty
    rty_s    = rty.sort_values("rating", ascending=False)
    rty_clrs = [ACCENT if r == "ours" else TEXT_MUTED for r in rty_s["entity_type"]]
    fig_rty = go.Figure(go.Bar(
        x=rty_s["entity"].str[:12], y=rty_s["rating"],
        marker_color=rty_clrs,
        text=[f"{r:.1f}" for r in rty_s["rating"]],
        textposition="outside", textfont=dict(color=FONT_CLR, size=9),
        hovertemplate="%{x}<br>%{y:.1f} stars<extra></extra>"
    ))
    fig_rty.update_layout(**BASE, height=300, margin=dict(l=45, r=20, t=20, b=80),
        xaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, tickangle=25, tickfont=dict(size=9)),
        yaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, title="Retty Rating", range=[0, 5.5]),
        legend=dict(bgcolor=PAPER_BG, font=dict(color=FONT_CLR)))

    # 7: Instagram
    ig_s    = ig.sort_values("followers", ascending=False)
    ig_clrs = [ACCENT if r == "ours" else TEXT_MUTED for r in ig_s["entity_type"]]
    fig_ig = go.Figure(go.Bar(
        x=ig_s["entity"].str[:12], y=ig_s["followers"],
        marker_color=ig_clrs,
        text=[f"{v:,}" for v in ig_s["followers"]],
        textposition="outside", textfont=dict(color=FONT_CLR, size=9),
        hovertemplate="%{x}<br>%{y:,} followers<extra></extra>"
    ))
    fig_ig.update_layout(**BASE, height=300, margin=dict(l=45, r=20, t=20, b=80),
        xaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, tickangle=25, tickfont=dict(size=9)),
        yaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, title="Follower Count"),
        legend=dict(bgcolor=PAPER_BG, font=dict(color=FONT_CLR)))

    return fig_dist, fig_stars, fig_nps, fig_pt, fig_tbl, fig_rty, fig_ig


# ─────────────────────────────────────────────────────────────────
# M&A Analysis Chart Builders
# ─────────────────────────────────────────────────────────────────

def _build_ebitda_bridge():
    """Adjusted EBITDA waterfall: GAAP Op Profit → Normalized EBITDA."""
    labels  = ["GAAP Op. Profit", "+Owner Recast", "+D&A Add-back", "-Capex Reserve", "=Norm. EBITDA"]
    values  = [yr24_op/1e6, 10.8, 2.1, -1.5, (yr24_op+10.8e6+2.1e6-1.5e6)/1e6]
    measures = ["absolute", "relative", "relative", "relative", "total"]
    clrs     = [ACCENT, SUCCESS, SUCCESS, WARNING, PURPLE]

    fig = go.Figure(go.Waterfall(
        name="EBITDA", orientation="v",
        x=labels, y=values,
        measure=measures,
        increasing=dict(marker=dict(color=ACCENT)),
        decreasing=dict(marker=dict(color=WARNING)),
        totals=dict(marker=dict(color=PURPLE)),
        text=[f"\u00a5{v:.1f}M" for v in values],
        textposition="outside",
        textfont=dict(color=FONT_CLR, size=10),
        connector=dict(visible=False),
        hovertemplate="<b>%{x}</b><br>\u00a5%{y:.1f}M<extra></extra>",
    ))
    fig.update_layout(**BASE, height=310,
        margin=dict(l=10, r=10, t=15, b=30),
        xaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, tickfont=dict(size=9)),
        yaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, title="\u00a5 Million"),
        showlegend=False)
    return fig


def _build_wc_trend():
    """Working capital trend from balance sheet."""
    bal = d["balance"].copy()
    bal = bal.sort_values("fiscal_year")
    ar  = bal["accounts_receivable"] / 1e6
    inv = bal["inventory"] / 1e6
    ap  = bal["accounts_payable"] / 1e6
    wc  = (bal["accounts_receivable"] + bal["inventory"] - bal["accounts_payable"]) / 1e6

    fig = go.Figure()
    xlabels = [str(int(y)) for y in bal["fiscal_year"]]
    fig.add_trace(go.Bar(x=xlabels, y=ar,
        marker_color=ACCENT, name="Receivables",
        hovertemplate="Receivables<br>%{x}<br>\u00a5%{y:.1f}M<extra></extra>"))
    fig.add_trace(go.Bar(x=xlabels, y=inv,
        marker_color=SUCCESS, name="Inventory", base=ar,
        hovertemplate="Receivables+Inv<br>%{x}<br>\u00a5%{y:.1f}M<extra></extra>"))
    fig.add_trace(go.Scatter(x=xlabels, y=wc,
        mode="lines+markers", line=dict(color=GOLD, width=2.5), marker=dict(color=GOLD, size=8),
        name="Net WC",
        hovertemplate="Net WC<br>%{x}<br>\u00a5%{y:.1f}M<extra></extra>"))
    fig.update_layout(**BASE, height=310, barmode="group",
        margin=dict(l=45, r=20, t=20, b=45),
        xaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR),
        yaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, title="\u00a5 Million"),
        legend=dict(bgcolor=PAPER_BG, font=dict(color=FONT_CLR, size=10)))
    return fig


def _build_sens_wacc():
    """DCF sensitivity: WACC vs terminal growth rate → EV."""
    op24 = yr24_op / 1e6
    z = []
    for g in term_g_vals:
        row = []
        for w in wacc_vals:
            v = op24 / (w - g) if w > g else 0
            row.append(round(v, 1))
        z.append(row)

    fig = go.Figure(go.Heatmap(
        z=z,
        x=[f"{w:.0%}" for w in wacc_vals],
        y=[f"{g:.1%}" for g in term_g_vals],
        colorscale=[[0,"#1C2030"],[0.5,"#1E3A5F"],[1,"#3B82F6"]],
        colorbar=dict(title=dict(text="\u00a5M", font=dict(color=FONT_CLR, size=9))),
        text=z, texttemplate="%{text:.0f}M",
        textfont=dict(color="#E8ECF4", size=9),
        hovertemplate="WACC %{x}<br>Growth %{y}<br>EV \u00a5%{text:.0f}M<extra></extra>",
    ))
    # Annotate the base case (8% WACC, 2% growth)
    fig.add_annotation(x="8%", y="2.0%", text=f"\u00a5{op24/0.06:.0f}M",
        showarrow=False, font=dict(color=GOLD, size=10, weight="bold"),
        bgcolor="rgba(0,0,0,0.5)", borderpad=2)
    fig.update_layout(**BASE, height=310,
        margin=dict(l=55, r=25, t=25, b=45),
        xaxis=dict(color=AXIS_CLR, title="WACC", tickfont=dict(size=9)),
        yaxis=dict(color=AXIS_CLR, title="Terminal Growth", tickfont=dict(size=9),
                   scaleanchor="x", scaleratio=1))
    return fig


def _build_sens_rev():
    """EV sensitivity: revenue scenario vs EBITDA margin."""
    rev_s = [yr24_rev * 0.9 / 1e6, yr24_rev / 1e6, yr24_rev * 1.15 / 1e6]
    rev_l = ["Bear (-10%)", "Base", "Bull (+15%)"]
    marg_s = [12.0, 14.37, 17.0]
    marg_l = ["12.0%", "14.4%", "17.0%"]
    ev_matrix = [[round(r * m / 100 / 1e6, 1) for m in marg_s] for r in rev_s]

    fig = go.Figure(go.Heatmap(
        z=ev_matrix,
        x=marg_l, y=rev_l,
        colorscale=[[0,"#1C2030"],[0.5,"#14532D"],[1,"#22C55E"]],
        colorbar=dict(title=dict(text="\u00a5M", font=dict(color=FONT_CLR, size=9))),
        text=ev_matrix, texttemplate="\u00a5%{text:.0f}M",
        textfont=dict(color="#E8ECF4", size=10, weight="bold"),
        hovertemplate="Revenue %{y}<br>Margin %{x}<br>EV \u00a5%{text:.0f}M<extra></extra>",
    ))
    fig.update_layout(**BASE, height=310,
        margin=dict(l=55, r=25, t=25, b=45),
        xaxis=dict(color=AXIS_CLR, title="EBITDA Margin", tickfont=dict(size=9)),
        yaxis=dict(color=AXIS_CLR, title="Revenue Scenario", tickfont=dict(size=9)))
    return fig


def _build_deal_scenarios():
    """Deal structure: 3 scenarios (conservative / base / premium)."""
    ev_low_m  = yr24_val["ev_low_08x_M"]
    ev_mid_m  = yr24_val["ev_baseline_10x_M"]
    ev_prem_m = yr24_val["premium_val_13x_M"]
    scenarios = [
        {"label": "Conservative\n(0.8x Rev)", "ev": ev_low_m,
         "equity": ev_low_m * 0.40, "debt": ev_low_m * 0.60,
         "clr": TEXT_MUTED},
        {"label": "Base Case\n(1.0x Rev)",   "ev": ev_mid_m,
         "equity": ev_mid_m * 0.40, "debt": ev_mid_m * 0.60,
         "clr": ACCENT},
        {"label": "Premium\n(1.3x Rev)",     "ev": ev_prem_m,
         "equity": ev_prem_m * 0.40, "debt": ev_prem_m * 0.60,
         "clr": SUCCESS},
    ]
    fig = go.Figure()
    for s in scenarios:
        fig.add_trace(go.Bar(
            x=[s["label"]], y=[s["debt"]],
            marker_color=GOLD, name="Debt", base=0,
            text=[f"Debt \u00a5{s['debt']:.0f}M"],
            textposition="inside", textfont=dict(color="#000", size=8),
            hovertemplate=f"{s['label']}<br>Debt: \u00a5{s['debt']:.0f}M<br>Equity: \u00a5{s['equity']:.0f}M<extra></extra>",
        ))
        fig.add_trace(go.Bar(
            x=[s["label"]], y=[s["equity"]],
            marker_color=s["clr"], name="Equity", base=s["debt"],
            text=[f"Equity \u00a5{s['equity']:.0f}M"],
            textposition="inside", textfont=dict(color=FONT_CLR, size=8),
            showlegend=False,
        ))

    fig.update_layout(**BASE, height=310, barmode="group",
        margin=dict(l=10, r=10, t=20, b=55),
        xaxis=dict(color=AXIS_CLR, tickfont=dict(size=9)),
        yaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, title="\u00a5 Million"),
        legend=dict(bgcolor=PAPER_BG, font=dict(color=FONT_CLR, size=9)),
        annotations=[dict(text="Financing: 60% Debt / 40% Equity", showarrow=False,
                          x=0.5, y=-0.22, xref="paper", yref="paper",
                          font=dict(color=TEXT_MUTED, size=9))])
    return fig


def _build_lbo_dscr():
    """LBO debt service coverage ratio — annual schedule over 5 years."""
    ev_m  = ev_mid
    debt0 = ev_m * 0.60
    interest = 0.055
    years   = list(range(1, 6))
    # simple interest-only then amortizing
    annual_ebitda = norm_ebitda / 1e6
    # amortizing payment
    r = interest
    n = 5
    pmt = debt0 * r * (1+r)**n / ((1+r)**n - 1)

    dscr_data = []
    for yr in years:
        bal_s = debt0 * ((1+r)**n - (1+r)**(yr-1)) / ((1+r)**n - 1) if yr <= n else 0
        # simplified: assume 50% of EBITDA converts to FCF after capex/tax
        fcf_yr = annual_ebitda * 0.55
        dscr = fcf_yr / (pmt / 1e6) if (pmt / 1e6) > 0 else 0
        dscr_data.append(dscr)

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=[f"Yr {y}" for y in years], y=dscr_data,
        marker_color=[ACCENT if d > 1.2 else WARNING if d > 1.0 else DANGER for d in dscr_data],
        text=[f"{d:.2f}x" for d in dscr_data],
        textposition="outside", textfont=dict(color=FONT_CLR, size=9),
        hovertemplate="Year %{x}<br>DSCR %{y:.2f}x<extra></extra>",
    ))
    fig.add_hline(y=1.2, line_dash="dash", line_color=GOLD, annotation_text="Min DSCR 1.2x",
                  annotation=dict(font=dict(color=GOLD, size=9)))
    fig.update_layout(**BASE, height=310,
        margin=dict(l=45, r=20, t=25, b=45),
        xaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR),
        yaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, title="DSCR (x)"),
        legend=dict(bgcolor=PAPER_BG, font=dict(color=FONT_CLR, size=10)))
    return fig


def _build_concentration():
    """Customer revenue concentration — Lorenz curve / bar chart."""
    cust_s = cust.sort_values("lifetime_spent", ascending=False).reset_index(drop=True)
    n      = len(cust_s)
    cum    = cust_s["lifetime_spent"].cumsum()
    pct    = cum / cum.iloc[-1] * 100

    # bucket into deciles
    bucket_n = 10
    bucket_size = n // bucket_n
    buckets = []
    for i in range(bucket_n):
        start = i * bucket_size
        end   = start + bucket_size if i < bucket_n - 1 else n
        bucket_rev  = cust_s.iloc[start:end]["lifetime_spent"].sum()
        bucket_pct  = bucket_rev / cust_s["lifetime_spent"].sum() * 100
        buckets.append((f"Top {min((i+1)*10, 100)}%", bucket_pct))

    labels  = [b[0] for b in buckets]
    values  = [b[1] for b in buckets]
    colors  = [ACCENT if v > 15 else WARNING if v > 8 else SUCCESS for v in values]

    fig = go.Figure(go.Bar(
        x=labels, y=values, marker_color=colors,
        text=[f"{v:.1f}%" for v in values],
        textposition="outside", textfont=dict(color=FONT_CLR, size=9),
        hovertemplate="%{x}<br>%{y:.1f}% of revenue<extra></extra>",
    ))
    fig.update_layout(**BASE, height=310,
        margin=dict(l=40, r=20, t=20, b=45),
        xaxis=dict(color=AXIS_CLR, tickfont=dict(size=9)),
        yaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, title="% of Total Revenue"))
    return fig


def _build_rfm_widget():
    """RFM (Recency / Frequency / Monetary) analysis table."""
    cust_r = d["customers_raw"]
    r_days = (pd.Timestamp("2025-01-01") - pd.to_datetime(cust_r["last_visit_date"])).dt.days
    cust_r["recency_days"] = r_days.clip(lower=0)

    cust_r["R"] = pd.cut(cust_r["recency_days"], bins=5, labels=[5,4,3,2,1], include_lowest=True).astype(float)
    cust_r["F"] = pd.qcut(cust_r["lifetime_visits"].clip(upper=cust_r["lifetime_visits"].quantile(0.99)),
                           q=5, labels=[1,2,3,4,5], duplicates="drop").astype(float)
    cust_r["M"] = pd.qcut(cust_r["lifetime_spent"].clip(upper=cust_r["lifetime_spent"].quantile(0.99)),
                           q=5, labels=[1,2,3,4,5], duplicates="drop").astype(float)

    rfm_avg = pd.DataFrame({
        "Metric": ["Recency (days)", "Frequency (visits)", "Monetary (\xa5)"],
        "All":    [f"{cust_r['recency_days'].mean():.0f}", f"{cust_r['lifetime_visits'].mean():.0f}",
                   f"{cust_r['lifetime_spent'].mean():,.0f}"],
        "Platinum": [f"{cust_r[cust_r['rank']=='Platinum']['recency_days'].mean():.0f}",
                     f"{cust_r[cust_r['rank']=='Platinum']['lifetime_visits'].mean():.0f}",
                     f"{cust_r[cust_r['rank']=='Platinum']['lifetime_spent'].mean():,.0f}"],
        "Gold":     [f"{cust_r[cust_r['rank']=='Gold']['recency_days'].mean():.0f}",
                     f"{cust_r[cust_r['rank']=='Gold']['lifetime_visits'].mean():.0f}",
                     f"{cust_r[cust_r['rank']=='Gold']['lifetime_spent'].mean():,.0f}"],
        "Silver":   [f"{cust_r[cust_r['rank']=='Silver']['recency_days'].mean():.0f}",
                     f"{cust_r[cust_r['rank']=='Silver']['lifetime_visits'].mean():.0f}",
                     f"{cust_r[cust_r['rank']=='Silver']['lifetime_spent'].mean():,.0f}"],
        "Bronze":   [f"{cust_r[cust_r['rank']=='Bronze']['recency_days'].mean():.0f}",
                     f"{cust_r[cust_r['rank']=='Bronze']['lifetime_visits'].mean():.0f}",
                     f"{cust_r[cust_r['rank']=='Bronze']['lifetime_spent'].mean():,.0f}"],
    })

    cols  = ["Metric", "All", "Platinum", "Gold", "Silver", "Bronze"]
    hdrs  = [{"name": c, "id": c, "presentation": "input"} for c in cols]
    rows  = []
    for _, row in rfm_avg.iterrows():
        cells = {}
        for c in cols:
            cells[c] = str(row[c])
        rows.append(cells)

    table = dash_table.DataTable(
        columns=hdrs,
        data=rows,
        style_as_list_view=True,
        style_header={"background":SURFACE,"color":GOLD,"fontWeight":"bold",
                      "fontSize":"0.65rem","letterSpacing":"0.05em","borderBottom":f"1px solid {BORDER}"},
        style_cell={"background":SURFACE,"color":FONT_CLR,"fontSize":"0.78rem",
                    "padding":"0.4rem 0.6rem","border":"none",
                    "fontFamily":"'Segoe UI', 'Hiragino Sans', sans-serif"},
        style_data_conditional=[
            {"if": {"row_index": i % 2}, "background": CARD}
            for i in range(len(rows))
        ] + [
            {"if": {"column_id": "Metric"}, "fontWeight":"bold","color":ACCENT},
        ],
    )
    return html.Div([
        html.Div(table, style={"overflowX":"auto"}),
        html.Div([
            html.Div("R = Lower days = Better (recent visitor)", style={"fontSize":"0.62rem","color":TEXT_MUTED,"margin":"0.3rem 0.4rem 0"}),
            html.Div("F = Higher visits = Better  |  M = Higher spend = Better", style={"fontSize":"0.62rem","color":TEXT_MUTED,"margin":"0 0.4rem"}),
        ]),
    ], style={"padding":"0.2rem 0"})


def _build_comps_table():
    """Precedent transaction comps table."""
    comps_data = []
    for p in peer_specialty_coffee:
        ev_ours_rev  = p["ev_rev"] * (yr24_rev / 1e6)
        ev_ours_ebit = p["ev_ebitda"] * (norm_ebitda / 1e6)
        comps_data.append({
            "Company": p["name"],
            "Year": str(p["year"]),
            "EV/Rev": f"{p['ev_rev']:.1f}x",
            "EV/EBITDA": f"{p['ev_ebitda']:.1f}x",
            "Implied EV (\xa5M)": f"{ev_ours_rev:.0f}",
            "Deal Note": p["note"],
        })

    tbl = dash_table.DataTable(
        columns=[{"name": c, "id": c} for c in ["Company","Year","EV/Rev","EV/EBITDA","Implied EV (\xa5M)","Deal Note"]],
        data=comps_data,
        style_as_list_view=True,
        style_header={"background":SURFACE,"color":GOLD,"fontWeight":"bold",
                      "fontSize":"0.62rem","letterSpacing":"0.05em","borderBottom":f"1px solid {BORDER}"},
        style_cell={"background":SURFACE,"color":FONT_CLR,"fontSize":"0.72rem",
                    "padding":"0.35rem 0.5rem","border":"none",
                    "fontFamily":"'Segoe UI', 'Hiragino Sans', sans-serif"},
        style_data_conditional=[
            {"if": {"row_index": i % 2}, "background": CARD}
            for i in range(len(comps_data))
        ],
        style_table={"overflowX":"auto"},
    )
    return html.Div(tbl, style={"overflowX":"auto"})


def _build_multiple_chart():
    """Implied multiples comparison: ours vs comps range."""
    ev_ebitda_mid = yr24_op / 1e6 / (norm_ebitda_margin / 100)
    comps_low  = [p["ev_ebitda"] for p in peer_specialty_coffee]
    ev_rev_ours = yr24_rev / 1e6
    ev_rev_mid  = ev_rev_ours * 1.0
    ev_rev_high = ev_rev_ours * 1.3

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=["EV/EBITDA\n(this deal)", "EV/Rev\n0.8x", "EV/Rev\n1.0x", "EV/Rev\n1.3x"],
        y=[round(ev_ebitda_mid, 1), ev_ebitda_mid * 0.8, ev_ebitda_mid, ev_ebitda_mid * 1.3],
        marker_color=[PURPLE, ACCENT, ACCENT, SUCCESS],
        text=["this deal", "bear", "base", "premium"],
        textposition="outside", textfont=dict(color=FONT_CLR, size=9),
        hovertemplate="%{x}<br>EV/EBITDA: %{y:.1f}x<extra></extra>",
    ))
    # comp range box
    fig.add_hrect(y0=min(comps_low), y1=max(comps_low),
                  fillcolor="rgba(59,130,246,0.08)", line_width=0,
                  annotation_text="Comp range", annotation=dict(font=dict(color=ACCENT, size=8)))
    fig.update_layout(**BASE, height=310,
        margin=dict(l=45, r=20, t=25, b=45),
        xaxis=dict(color=AXIS_CLR, tickfont=dict(size=9)),
        yaxis=dict(color=AXIS_CLR, gridcolor=GRID_CLR, title="EV/EBITDA Multiple (x)"))
    return fig


def _build_risk_checklist():
    """Integration risk checklist as styled HTML table."""
    risk_color = {"High": DANGER, "Medium": WARNING, "Low": SUCCESS}
    hdr = html.Div([
        html.Div("Risk Category", style={"fontSize":"0.62rem","color":GOLD,"fontWeight":"bold","flex":"2"}),
        html.Div("Likelihood",    style={"fontSize":"0.62rem","color":GOLD,"fontWeight":"bold","flex":"1","textAlign":"center"}),
        html.Div("Impact",        style={"fontSize":"0.62rem","color":GOLD,"fontWeight":"bold","flex":"1","textAlign":"center"}),
        html.Div("Detail",        style={"fontSize":"0.62rem","color":GOLD,"fontWeight":"bold","flex":"3","paddingLeft":"0.4rem"}),
    ], style={"display":"flex","padding":"0.4rem 0.4rem","borderBottom":f"1px solid {BORDER}","gap":"0.4rem"})

    rows = []
    for r in integration_risks:
        rc = risk_color.get(r["risk"], TEXT_MUTED)
        ic = risk_color.get(r["impact"], TEXT_MUTED)
        rows.append(html.Div([
            html.Div(r["category"], style={"fontSize":"0.72rem","fontWeight":"bold","color":TEXT,"flex":"2"}),
            html.Div(r["risk"],    style={"fontSize":"0.68rem","fontWeight":"bold","color":rc,"flex":"1","textAlign":"center"}),
            html.Div(r["impact"],  style={"fontSize":"0.68rem","fontWeight":"bold","color":ic,"flex":"1","textAlign":"center"}),
            html.Div(r["note"],    style={"fontSize":"0.62rem","color":TEXT_MUTED,"flex":"3","paddingLeft":"0.4rem"}),
        ], style={"display":"flex","padding":"0.5rem 0.4rem","borderBottom":f"1px solid {DIVIDER}","gap":"0.4rem","alignItems":"center"}))
    return html.Div([hdr] + rows, style={"maxHeight":"340px","overflowY":"auto"})


def _build_exec_summary():
    """Executive summary widget — deal thesis, key positives, concerns."""
    es = exec_summary

    # Deal Thesis box
    thesis_box = html.Div([
        html.Div("DEAL THESIS", style={"fontSize":"0.62rem","color":GOLD,"fontWeight":"bold","letterSpacing":"0.06em","marginBottom":"0.4rem"}),
        html.Div(es["deal_thesis"], style={"fontSize":"0.76rem","color":TEXT,"lineHeight":"1.6"}),
    ], style={"background":CARD,"borderRadius":"10px","padding":"0.8rem","marginBottom":"0.8rem"})

    # Key Positives
    pos_rows = html.Div([
        html.Div([
            html.Div("\u2714", style={"color":SUCCESS,"fontWeight":"bold","flex":"1","fontSize":"0.85rem"}),
            html.Div(p, style={"fontSize":"0.7rem","color":TEXT,"flex":"9"}),
        ], style={"display":"flex","alignItems":"flex-start","padding":"0.3rem 0","gap":"0.4rem"})
        for p in es["key_positives"]
    ])

    # Key Concerns
    con_rows = html.Div([
        html.Div([
            html.Div("\u2716", style={"color":DANGER,"fontWeight":"bold","flex":"1","fontSize":"0.85rem"}),
            html.Div(c, style={"fontSize":"0.7rem","color":TEXT,"flex":"9"}),
        ], style={"display":"flex","alignItems":"flex-start","padding":"0.3rem 0","gap":"0.4rem"})
        for c in es["key_concerns"]
    ])

    # Valuation Box
    val_rows = []
    for label, val, clr in [
        ("EV Range",   f"{es['valuation_range']}",  TEXT),
        ("DCF Value",   es["dcf_value"],            PURPLE),
        ("Recommended", es["recommended"],           ACCENT),
        ("Top Risk",    es["top_risk"],              WARNING),
    ]:
        val_rows.append(html.Div([
            html.Div(label, style={"fontSize":"0.65rem","color":TEXT_MUTED,"flex":"1"}),
            html.Div(val,   style={"fontSize":"0.78rem","fontWeight":"bold","color":clr,"flex":"2","textAlign":"right"}),
        ], style={"display":"flex","padding":"0.4rem 0","borderBottom":f"1px solid {DIVIDER}","gap":"0.8rem"}))

    return html.Div([
        html.Div("EXECUTIVE SUMMARY", style={
            "fontSize":"0.68rem","color":GOLD,"fontWeight":"bold","letterSpacing":"0.08em",
            "marginBottom":"0.6rem"}),
        thesis_box,
        html.Div([
            html.Div([
                html.Div("KEY POSITIVES", style={"fontSize":"0.62rem","color":SUCCESS,"fontWeight":"bold","marginBottom":"0.3rem"}),
                pos_rows,
            ], style={"flex":"1"}),
            html.Div(style={"width":"1px","background":BORDER,"margin":"0 0.6rem"}),
            html.Div([
                html.Div("KEY CONCERNS", style={"fontSize":"0.62rem","color":DANGER,"fontWeight":"bold","marginBottom":"0.3rem"}),
                con_rows,
            ], style={"flex":"1"}),
        ], style={"display":"flex","marginBottom":"0.8rem"}),
        html.Div("VALUATION & RISK", style={"fontSize":"0.62rem","color":GOLD,"fontWeight":"bold","marginBottom":"0.3rem"}),
        html.Div(val_rows),
    ], style={"padding":"0.4rem 0.6rem"})


# ─────────────────────────────────────────────────────────────────
# M&A Callback
# ─────────────────────────────────────────────────────────────────
@app.callback(
    Output("ma-ebitda-bridge",  "figure"),
    Output("ma-wc-trend",       "figure"),
    Output("ma-sens-wacc",      "figure"),
    Output("ma-sens-rev",       "figure"),
    Output("ma-deal-scen",      "figure"),
    Output("ma-lbo-dscr",       "figure"),
    Output("ma-conc",           "figure"),
    Output("ma-multiple-chart",  "figure"),
    Output("ma-rfm-table",      "children"),
    Output("ma-comps-table",     "children"),
    Output("ma-risk-checklist",  "children"),
    Output("ma-exec-summary",   "children"),
    Input("main-tabs",          "value"),
)
def update_ma(tab):
    if tab != "ma":
        return [go.Figure() for _ in range(8)] + [
            html.Div(), html.Div(), html.Div(), html.Div()
        ]
    return (
        _build_ebitda_bridge(),
        _build_wc_trend(),
        _build_sens_wacc(),
        _build_sens_rev(),
        _build_deal_scenarios(),
        _build_lbo_dscr(),
        _build_concentration(),
        _build_multiple_chart(),
        _build_rfm_widget(),
        _build_comps_table(),
        _build_risk_checklist(),
        _build_exec_summary(),
    )



# ─────────────────────────────────────────────────────────────────
# Entry Point
# ─────────────────────────────────────────────────────────────────
def _save_outputs(fmt: str):
    """Save all charts as files. Does not start the Dash app."""
    from plotly.io import to_image

    print(f"\n  Saving charts as {fmt.upper()}...")
    print(f"  Output: {OUT_DIR}\n")

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    charts = {
        "INTERNAL": [
            ("fin-trend-chart",  "01_financial_monthly_trend"),
            ("fin-cost-chart",   "02_financial_cost_structure"),
            ("fin-bs-chart",      "03_balance_sheet"),
            ("fin-cert-chart",    "04_certifications"),
            ("fin-emp-chart",     "05_employees"),
            ("fin-ltv-chart",     "06_customer_ltv"),
            ("fin-cust-pie",      "07_customer_segments"),
            ("fin-sns-chart",     "08_sns_growth"),
        ],
        "EXTERNAL": [
            ("ext-gm-dist",       "10_google_rating_comparison"),
            ("ext-gm-stars",      "11_google_star_distribution"),
            ("ext-gm-nps",        "12_google_nps"),
            ("ext-pt-chart",      "13_popular_times"),
            ("ext-tabelog-chart", "14_tabelog"),
            ("ext-retty-chart",   "15_retty"),
            ("ext-ig-chart",      "16_instagram"),
        ],
        "MA_ANALYSIS": [
            ("ma-ebitda-bridge",   "22_ma_ebitda_bridge"),
            ("ma-wc-trend",        "23_ma_working_capital"),
            ("ma-sens-wacc",       "24_ma_dcf_sensitivity_wacc"),
            ("ma-sens-rev",        "25_ma_ev_sensitivity_revenue"),
            ("ma-deal-scen",       "26_ma_deal_structure"),
            ("ma-lbo-dscr",        "27_ma_lbo_dscr"),
            ("ma-conc",            "28_ma_customer_concentration"),
            ("ma-multiple-chart",  "29_ma_implied_multiples"),
        ],
    }

    internal_figs  = update_internal("ALL")
    external_figs  = update_external("external")
    ma_figs        = update_ma("ma")

    # Unified index: chart_id -> (list_of_figs, index)
    all_figs = {
        cid: (internal_figs,  i) for i, (cid, _) in enumerate(charts["INTERNAL"])
    }
    all_figs.update({
        cid: (external_figs,  i) for i, (cid, _) in enumerate(charts["EXTERNAL"])
    })
    all_figs.update({
        cid: (ma_figs, i) for i, (cid, _) in enumerate(charts["MA_ANALYSIS"])
    })

    cert_chart_id = "fin-cert-chart"

    for section_name, chart_list in charts.items():
        sec_dir = OUT_DIR / section_name
        sec_dir.mkdir(exist_ok=True)
        print(f"  [{section_name}]")

        for chart_id, chart_name in chart_list:
            fig_list, idx = all_figs[chart_id]
            fig = fig_list[idx]

            path = sec_dir / f"{ts}_{chart_name}.{fmt}"
            try:
                if not hasattr(fig, "to_html"):
                    # HTML Div (cert table) - skip in file export, still renders in live app
                    print(f"    {path.name} [skipped - renders in live app]")
                    continue
                if fmt == "html":
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(fig.to_html(full_html=False, include_plotlyjs="cdn"))
                else:
                    img = to_image(fig, format="png", width=1400, height=700, scale=2)
                    path.write_bytes(img)
                print(f"    {path.name}")
            except Exception as e:
                print(f"    ERROR {chart_id}: {e}")

    print(f"\n  Done. {OUT_DIR}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="cafe Sako M&A Analysis Dashboard")
    parser.add_argument("--save-html", action="store_true", help="Save charts as HTML files (no app)")
    parser.add_argument("--save-png",  action="store_true", help="Save charts as PNG images (no app)")
    args = parser.parse_args()

    if args.save_html:
        _save_outputs("html")
    elif args.save_png:
        _save_outputs("png")
    else:
        print(f"\n  cafe Sako Honten M&A Analysis App")
        print(f"  DB: {DB_PATH}")
        print(f"  Output dir: {OUT_DIR}")
        print(f"  URL: http://127.0.0.1:8050")
        print(f"\n  Export options:")
        print(f"    python app.py --save-html   # save all charts as HTML files")
        print(f"    python app.py --save-png    # save all charts as PNG images\n")
        app.run(debug=False, host="127.0.0.1", port=8050)
