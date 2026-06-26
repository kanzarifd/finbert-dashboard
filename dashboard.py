"""
Lab 4 — Streamlit Dashboard
FinBERT Financial Sentiment Dashboard
"""

import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from database.db import init_db, get_db_connection

# ─────────────────────────────────────────
DB_PATH   = os.path.join(os.path.dirname(__file__), "database", "finance.db")
API_BASE  = "http://localhost:5000"
COMPANIES = ["TSLA", "AAPL", "MSFT", "AMZN", "GOOGL", "NVDA", "META", "NFLX"]

SENTIMENT_COLORS = {
    "positive": "#22c55e",
    "neutral":  "#f59e0b",
    "negative": "#ef4444",
}
DARK_BG   = "#0f0f1a"
CARD_BG   = "#1a1a2e"
BORDER    = "#2a2a4a"
TEXT_MUTED = "#8888aa"
# ─────────────────────────────────────────

st.set_page_config(
    page_title="FinBERT Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(f"""
<style>
    /* ── Global dark background ── */
    html, body, [data-testid="stAppViewContainer"] {{
        background-color: {DARK_BG};
        color: #e2e2f0;
    }}
    [data-testid="stSidebar"] {{
        background-color: {CARD_BG};
        border-right: 1px solid {BORDER};
    }}
    /* ── Metric cards ── */
    [data-testid="metric-container"] {{
        background: {CARD_BG};
        border: 1px solid {BORDER};
        border-radius: 12px;
        padding: 14px 18px;
    }}
    /* ── Sentiment badges ── */
    .badge {{
        display: inline-block;
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 700;
        letter-spacing: 0.05em;
        text-transform: uppercase;
    }}
    .badge-positive {{ background: #14532d; color: #4ade80; }}
    .badge-neutral  {{ background: #451a03; color: #fbbf24; }}
    .badge-negative {{ background: #450a0a; color: #f87171; }}
    /* ── News card ── */
    .news-card {{
        background: {CARD_BG};
        border: 1px solid {BORDER};
        border-radius: 10px;
        padding: 14px 18px;
        margin-bottom: 10px;
    }}
    .news-headline {{
        font-size: 0.95rem;
        font-weight: 600;
        color: #e2e2f0;
        margin-bottom: 6px;
    }}
    .news-meta {{
        font-size: 0.78rem;
        color: {TEXT_MUTED};
    }}
    /* ── Tab styling ── */
    button[data-baseweb="tab"] {{
        color: {TEXT_MUTED} !important;
    }}
    button[data-baseweb="tab"][aria-selected="true"] {{
        color: #ffffff !important;
        border-bottom: 2px solid #6366f1 !important;
    }}
    /* ── Divider ── */
    hr {{ border-color: {BORDER}; }}
    /* ── Subheader ── */
    h2, h3 {{ color: #c7c7e8 !important; }}
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────
def fetch_news(company=""):
    try:
        r = requests.get(f"{API_BASE}/get-news", params={"company": company}, timeout=3)
        return r.json().get("news", [])
    except Exception:
        return _local_news(company)

def fetch_stocks(symbol=""):
    try:
        r = requests.get(f"{API_BASE}/get-stocks", params={"symbol": symbol}, timeout=3)
        return r.json().get("stocks", [])
    except Exception:
        return _local_stocks(symbol)

def analyze_text(text, company):
    try:
        r = requests.post(f"{API_BASE}/analyze",
                          json={"text": text, "company": company}, timeout=10)
        return r.json()
    except Exception:
        from models.sentiment import analyze_sentiment
        result = analyze_sentiment(text)
        label  = result["label"]
        return {
            "sentiment": label,
            "score": result["score"],
            "emoji": {"positive": "👍", "neutral": "😐", "negative": "👎"}.get(label, "❓"),
        }

def _local_news(company=""):
    init_db(DB_PATH)
    conn = get_db_connection(DB_PATH)
    if company:
        rows = conn.execute(
            "SELECT * FROM news WHERE company=? ORDER BY date DESC LIMIT 20", (company,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM news ORDER BY date DESC LIMIT 50").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def _local_stocks(symbol=""):
    init_db(DB_PATH)
    conn = get_db_connection(DB_PATH)
    if symbol:
        rows = conn.execute(
            "SELECT * FROM stocks WHERE symbol=? ORDER BY date DESC LIMIT 30", (symbol,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM stocks ORDER BY date DESC LIMIT 100").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def plotly_dark_layout():
    """Shared dark layout settings for all charts."""
    return dict(
        plot_bgcolor="#16162a",
        paper_bgcolor="#16162a",
        font=dict(color="#c7c7e8", family="Inter, sans-serif"),
        xaxis=dict(gridcolor="#2a2a4a", linecolor="#2a2a4a"),
        yaxis=dict(gridcolor="#2a2a4a", linecolor="#2a2a4a"),
        margin=dict(t=30, b=30, l=10, r=10),
    )

def sentiment_badge(label):
    cls = f"badge-{label}"
    emoji = {"positive": "▲", "neutral": "●", "negative": "▼"}.get(label, "")
    return f'<span class="badge {cls}">{emoji} {label}</span>'


# ─────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────
with st.sidebar:
    st.image("https://huggingface.co/front/assets/huggingface_logo-noborder.svg", width=44)
    st.markdown("## ⚙️ Settings")

    selected_company = st.selectbox("🏢 Company", ["All"] + COMPANIES)
    company_filter   = "" if selected_company == "All" else selected_company

    st.divider()
    st.markdown("### 🤖 Analyze a Headline")
    new_headline = st.text_area(
        "Enter a financial news headline:",
        height=110,
        placeholder="e.g. Tesla Q2 profits surge 35% beating analyst expectations...",
    )
    analyze_btn = st.button("🔍 Run Analysis", type="primary", use_container_width=True)

    st.divider()
    st.caption("Flask · SQLite · FinBERT · Streamlit")


# ─────────────────────────────────────────
# Header
# ─────────────────────────────────────────
st.markdown("""
<h1 style='font-size:2rem; font-weight:800; color:#e2e2f0; margin-bottom:0;'>
    📈 FinBERT Sentiment Dashboard
</h1>
<p style='color:#8888aa; margin-top:4px; font-size:0.9rem;'>
    AI-powered financial news sentiment analysis · Powered by FinBERT
</p>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────
# Analysis Result Banner
# ─────────────────────────────────────────
if analyze_btn and new_headline.strip():
    with st.spinner("⏳ FinBERT is analyzing..."):
        res = analyze_text(new_headline, company_filter or "UNKNOWN")

    label = res.get("sentiment", "neutral").lower()
    score = res.get("score", 0)
    emoji = res.get("emoji", "")
    color = SENTIMENT_COLORS.get(label, "#8888aa")

    st.markdown(f"""
    <div style='background:{CARD_BG}; border:1px solid {color}; border-radius:12px;
                padding:18px 22px; margin:14px 0;'>
        <div style='font-size:0.78rem; color:{TEXT_MUTED}; text-transform:uppercase;
                    letter-spacing:.08em; margin-bottom:6px;'>Analysis Result</div>
        <div style='font-size:1.4rem; font-weight:700; color:{color};'>
            {emoji} {label.upper()}
            <span style='font-size:1rem; color:#aaa; font-weight:400; margin-left:12px;'>
                {score:.1%} confidence
            </span>
        </div>
        <div style='font-size:0.82rem; color:{TEXT_MUTED}; margin-top:6px;'>
            Company: <strong style='color:#c7c7e8;'>{company_filter or "UNKNOWN"}</strong>
            &nbsp;·&nbsp; Result saved to database.
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.divider()


# ─────────────────────────────────────────
# Tabs
# ─────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["📊 Stock Prices", "📰 News Feed", "📉 Sentiment Analytics"])


# ── Tab 1: Stocks ─────────────────────────
with tab1:
    stocks_data = fetch_stocks(company_filter)

    if stocks_data:
        df_s = pd.DataFrame(stocks_data)

        # KPI metric cards
        st.subheader("💹 Today's Prices")
        cols = st.columns(min(len(df_s), 4))
        for i, (_, row) in enumerate(df_s.iterrows()):
            with cols[i % 4]:
                st.metric(
                    label=row["symbol"],
                    value=f"${row['price']:.2f}",
                    delta=f"{row['change']:+.2f}%",
                )

        st.divider()

        # Bar chart – one distinct color per symbol
        st.subheader("📊 Price Comparison")
        fig = px.bar(
            df_s,
            x="symbol",
            y="price",
            color="symbol",
            text="price",
            color_discrete_sequence=px.colors.qualitative.Bold,
            labels={"symbol": "Company", "price": "Price ($)"},
        )
        fig.update_traces(texttemplate="$%{y:.2f}", textposition="outside")
        fig.update_layout(showlegend=False, **plotly_dark_layout())
        st.plotly_chart(fig, use_container_width=True)

        # Change % scatter
        if "change" in df_s.columns:
            st.subheader("📈 Daily Change (%)")
            df_s["color"] = df_s["change"].apply(
                lambda v: "#22c55e" if v > 0 else ("#ef4444" if v < 0 else "#f59e0b")
            )
            fig2 = go.Figure(go.Bar(
                x=df_s["symbol"],
                y=df_s["change"],
                marker_color=df_s["color"],
                text=df_s["change"].apply(lambda v: f"{v:+.2f}%"),
                textposition="outside",
            ))
            fig2.update_layout(
                xaxis_title="Company",
                yaxis_title="Change (%)",
                **plotly_dark_layout(),
            )
            st.plotly_chart(fig2, use_container_width=True)

    else:
        st.info("No stock data available. Make sure the Flask API is running.")


# ── Tab 2: News Feed ──────────────────────
with tab2:
    news_data = fetch_news(company_filter)

    if news_data:
        st.subheader(f"📰 {len(news_data)} Articles")

        # Quick filter
        filter_col1, filter_col2 = st.columns([1, 3])
        with filter_col1:
            sentiment_filter = st.selectbox(
                "Filter by sentiment",
                ["All", "positive", "neutral", "negative"],
                key="news_filter",
            )

        filtered = news_data if sentiment_filter == "All" else [
            n for n in news_data if n.get("sentiment", "").lower() == sentiment_filter
        ]

        st.caption(f"Showing {len(filtered)} articles")

        for item in filtered:
            label = item.get("sentiment", "neutral").lower()
            score = item.get("score", 0)
            headline = item.get("headline", "N/A")
            company  = item.get("company", "?")
            date     = item.get("date", "")

            st.markdown(f"""
            <div class="news-card">
                <div class="news-headline">{headline}</div>
                <div class="news-meta">
                    {sentiment_badge(label)}
                    &nbsp;
                    <span style='color:#6366f1; font-weight:600;'>{company}</span>
                    &nbsp;·&nbsp; Confidence: <strong>{score:.0%}</strong>
                    {"&nbsp;·&nbsp; " + date if date else ""}
                </div>
            </div>
            """, unsafe_allow_html=True)

    else:
        st.info("No news available. Try fetching data from the API.")


# ── Tab 3: Sentiment Analytics ────────────
with tab3:
    news_data = fetch_news(company_filter)

    if news_data:
        df_n = pd.DataFrame(news_data)

        # Summary KPIs
        total   = len(df_n)
        pos_pct = (df_n["sentiment"] == "positive").mean()
        neg_pct = (df_n["sentiment"] == "negative").mean()
        neu_pct = (df_n["sentiment"] == "neutral").mean()

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Total Articles",    total)
        k2.metric("Positive",          f"{pos_pct:.0%}")
        k3.metric("Neutral",           f"{neu_pct:.0%}")
        k4.metric("Negative",          f"{neg_pct:.0%}")

        st.divider()

        col1, col2 = st.columns(2)

        # Donut chart
        with col1:
            st.subheader("🍩 Sentiment Distribution")
            counts = df_n["sentiment"].value_counts().reset_index()
            counts.columns = ["sentiment", "count"]
            fig_pie = px.pie(
                counts,
                names="sentiment",
                values="count",
                hole=0.55,
                color="sentiment",
                color_discrete_map=SENTIMENT_COLORS,
            )
            fig_pie.update_traces(textinfo="percent+label", textfont_size=13)
            fig_pie.update_layout(**plotly_dark_layout())
            st.plotly_chart(fig_pie, use_container_width=True)

        # Grouped bar by company
        with col2:
            st.subheader("🏢 Sentiment by Company")
            if "company" in df_n.columns:
                grp = df_n.groupby(["company", "sentiment"]).size().reset_index(name="count")
                fig_bar = px.bar(
                    grp,
                    x="company",
                    y="count",
                    color="sentiment",
                    barmode="group",
                    color_discrete_map=SENTIMENT_COLORS,
                    labels={"company": "Company", "count": "Articles"},
                )
                fig_bar.update_layout(showlegend=True, **plotly_dark_layout())
                st.plotly_chart(fig_bar, use_container_width=True)

        # Sentiment trend over time (if date column present)
        if "date" in df_n.columns:
            st.subheader("📅 Sentiment Over Time")
            try:
                df_n["date"] = pd.to_datetime(df_n["date"])
                trend = (
                    df_n.groupby(["date", "sentiment"])
                    .size()
                    .reset_index(name="count")
                )
                fig_trend = px.line(
                    trend,
                    x="date",
                    y="count",
                    color="sentiment",
                    color_discrete_map=SENTIMENT_COLORS,
                    markers=True,
                    labels={"date": "Date", "count": "Articles"},
                )
                fig_trend.update_layout(**plotly_dark_layout())
                st.plotly_chart(fig_trend, use_container_width=True)
            except Exception:
                pass  # skip if date format is inconsistent

    else:
        st.info("Not enough data to generate analytics. Fetch news from the API first.")