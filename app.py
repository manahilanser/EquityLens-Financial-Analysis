
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from pathlib import Path

# ============================================================
# EQUITYLENS | INTERACTIVE EQUITY VALUATION & ANALYSIS
# ============================================================

st.set_page_config(
    page_title="EquityLens | Equity Research",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -------------------- DESIGN --------------------

st.markdown("""
<style>
    .stApp {background-color: #0E1420;}
    [data-testid="stSidebar"] {background-color: #151F2E;}
    [data-testid="stMetric"] {
        background-color: #1B293B;
        padding: 15px;
        border-radius: 10px;
        border: 1px solid #304258;
    }
    h1, h2, h3 {color: #F1F5F9;}
    .intro {
        background-color: #1B293B;
        padding: 22px;
        border-radius: 12px;
        border-left: 4px solid #40C9A2;
    }
    .small-note {color: #AAB8C8; font-size: 13px;}
</style>
""", unsafe_allow_html=True)

# -------------------- DATA LOADING --------------------

@st.cache_data
def load_data():
    ranked = pd.read_csv("equitylens_ranked.csv")
    full = pd.read_csv("equitylens_full.csv")
    historical = pd.read_csv("equitylens_historical.csv")

    for df in [ranked, full, historical]:
        df.columns = df.columns.astype(str).str.strip()

    return ranked, full, historical


try:
    ranked, full, historical = load_data()
except Exception as error:
    st.error("Unable to load the project datasets.")
    st.write("Check that all three CSV files are in the GitHub repository beside app.py.")
    st.exception(error)
    st.stop()


# -------------------- DATA CLEANING --------------------

yield_columns = [
    "Earnings Yield",
    "Enterprise Yield",
    "FCF Yield",
    "Gross Profits Yield"
]

for col in yield_columns:
    if col in full.columns:
        full[col] = pd.to_numeric(full[col], errors="coerce")
    if col in ranked.columns:
        ranked[col] = pd.to_numeric(ranked[col], errors="coerce")

if "Composite Rank" in ranked.columns:
    ranked["Composite Rank"] = pd.to_numeric(
        ranked["Composite Rank"], errors="coerce"
    )

historical = historical.replace(["n.a.", "N/A", "na", ""], np.nan)

for col in historical.columns:
    if col != "ID":
        historical[col] = pd.to_numeric(historical[col], errors="coerce")

available_yields = [
    col for col in yield_columns if col in full.columns
]

if not available_yields:
    st.error("No valuation yield columns were found in the company dataset.")
    st.stop()


# -------------------- HELPER FUNCTIONS --------------------

def company_name(row):
    return str(row.get("Company", row.get("Ticker", "Unknown")))


def format_yield(value):
    if pd.isna(value):
        return "N/A"
    return f"{value:.2%}"


def classify_company(row):
    if "Composite Rank" not in row.index:
        return "Unclassified"

    rank = row["Composite Rank"]

    if pd.isna(rank):
        return "Unclassified"

    if rank <= len(ranked) * 0.20:
        return "LONG research candidate"

    if rank >= len(ranked) * 0.80:
        return "SHORT research candidate"

    return "HOLD / WATCH"


# -------------------- NAVIGATION --------------------

st.sidebar.title("📊 EQUITYLENS")
st.sidebar.caption("Interactive Equity Research Platform")
st.sidebar.divider()

page = st.sidebar.radio(
    "MAIN NAVIGATION",
    [
        "Home",
        "Market Overview",
        "Stock Screener",
        "Long / Short Analysis",
        "Valuation Rankings",
        "Company Analysis",
        "Historical Accounting",
        "Backtesting"
    ]
)

st.sidebar.divider()
st.sidebar.caption("EQUITY SCREENER FILTERS")

# Filters are displayed in the sidebar for easy access.

filtered = full.copy()

if "Sector" in filtered.columns:
    sector_options = sorted(
        filtered["Sector"].dropna().unique().tolist()
    )

    selected_sectors = st.sidebar.multiselect(
        "Industry / Sector",
        sector_options,
        default=sector_options
    )

    filtered = filtered[
        filtered["Sector"].isin(selected_sectors)
    ]

search_term = st.sidebar.text_input(
    "Company or ticker search",
    placeholder="e.g. MSFT"
)

if search_term:
    search_mask = filtered["Ticker"].astype(str).str.contains(
        search_term, case=False, na=False
    ) if "Ticker" in filtered.columns else pd.Series(
        False, index=filtered.index
    )

    if "Company" in filtered.columns:
        search_mask |= filtered["Company"].astype(str).str.contains(
            search_term, case=False, na=False
        )

    filtered = filtered[search_mask]

st.sidebar.markdown("**Valuation yield ranges**")

for col in available_yields:
    values = pd.to_numeric(filtered[col], errors="coerce").dropna()

    if not values.empty:
        minimum = float(values.min())
        maximum = float(values.max())

        if minimum < maximum:
            low, high = st.sidebar.slider(
                col,
                min_value=minimum,
                max_value=maximum,
                value=(minimum, maximum),
                key="sidebar_" + col
            )

            filtered = filtered[
                filtered[col].between(low, high)
            ]

st.sidebar.divider()
st.sidebar.caption(
    "Filters apply to the company universe. "
    "Historical anonymous-company analysis is separate."
)


# Apply the same active universe filters to ranking-based pages and charts.
if "Ticker" in filtered.columns and "Ticker" in ranked.columns:
    filtered_tickers = set(filtered["Ticker"].dropna().astype(str))
    filtered_ranked = ranked[
        ranked["Ticker"].dropna().astype(str).isin(filtered_tickers)
    ].copy()
else:
    filtered_ranked = ranked.copy()

# Re-rank the filtered subset so the top/bottom 20% reflect the
# companies currently selected by the user, while retaining the
# original universe rank for reference.
if "Composite Rank" in filtered_ranked.columns and not filtered_ranked.empty:
    filtered_ranked["Universe Composite Rank"] = filtered_ranked["Composite Rank"]
    filtered_ranked = filtered_ranked.sort_values(
        "Universe Composite Rank", ascending=True
    ).copy()
    filtered_ranked["Composite Rank"] = np.arange(
        1, len(filtered_ranked) + 1
    )


# ============================================================
# HOME
# ============================================================

if page == "Home":

    st.title("EquityLens")
    st.caption("INTERACTIVE EQUITY VALUATION & FINANCIAL ANALYSIS")

    st.markdown("""
    <div class="intro">
    <h2>Discover value. Understand performance.</h2>
    <p>
    EquityLens is an interactive equity research platform designed
    to evaluate publicly traded companies through fundamental
    valuation metrics and historical accounting performance.
    </p>
    <p>
    The platform compares earnings yield, enterprise yield,
    free cash flow yield and gross profits yield to identify
    relatively attractive and unattractive valuations.
    Users can screen companies, explore composite rankings,
    compare financial characteristics and investigate
    potential long and short research opportunities.
    </p>
    </div>
    """, unsafe_allow_html=True)

    st.write("")
    st.subheader("Platform at a glance")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Companies analysed", f"{len(full):,}")
    c2.metric("Valuation metrics", len(available_yields))
    c3.metric("Ranked companies", f"{len(ranked):,}")
    c4.metric("Historical sample", f"{len(historical):,}")

    st.divider()

    st.subheader("What can you explore?")

    left, right = st.columns(2)

    with left:
        st.markdown("""
        **01 | Market and valuation analysis**

        - Explore company valuation yields
        - Compare companies and sectors
        - Review composite value rankings

        **02 | Stock screening**

        - Filter by industry
        - Search individual companies
        - Adjust valuation yield ranges
        """)

    with right:
        st.markdown("""
        **03 | Long / short research**

        - Identify relatively attractive valuations
        - Flag potentially expensive companies
        - Review the reasoning behind classifications

        **04 | Historical analysis**

        - Examine accounting ratios
        - Compare anonymous companies
        - Construct the classroom portfolio
        """)

    st.divider()

    st.subheader("Our investment approach")

    st.write("""
    EquityLens uses a relative valuation approach. Higher valuation
    yields generally indicate more financial earnings, operating
    earnings, free cash flow or gross profit relative to the
    company's market or enterprise value.

    Individual metrics are combined into a composite ranking to
    help compare companies across multiple valuation measures.
    """)

    st.info(
        "EquityLens is an educational research tool. "
        "Valuation signals are not guarantees of future performance."
    )


# ============================================================
# MARKET OVERVIEW
# ============================================================

elif page == "Market Overview":

    st.title("Market Overview")
    st.write("Explore the valuation characteristics of the company universe.")

    c1, c2, c3 = st.columns(3)

    c1.metric("Companies", len(full))
    c2.metric("Companies after filters", len(filtered))
    c3.metric("Valuation measures", len(available_yields))

    st.divider()

    st.subheader("Average valuation yields")

    averages = (
        filtered[available_yields]
        .mean()
        .reset_index()
    )

    averages.columns = ["Metric", "Average Yield"]

    fig = px.bar(
        averages,
        x="Metric",
        y="Average Yield",
        title="Average Yield by Valuation Metric",
        text_auto=".2%"
    )

    st.plotly_chart(fig, use_container_width=True)

    if "Sector" in filtered.columns:
        st.subheader("Sector comparison")

        metric = st.selectbox(
            "Choose a valuation measure",
            available_yields
        )

        sector_data = (
            filtered.groupby("Sector")[metric]
            .mean()
            .reset_index()
            .sort_values(metric, ascending=False)
        )

        fig = px.bar(
            sector_data,
            x="Sector",
            y=metric,
            title=f"{metric} by Sector"
        )

        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Valuation yield distribution")

    distribution_metric = st.selectbox(
        "Choose a metric to view its distribution",
        available_yields,
        key="market_distribution_metric"
    )
    distribution_data = filtered[[distribution_metric]].dropna()
    if not distribution_data.empty:
        fig = px.histogram(
            distribution_data,
            x=distribution_metric,
            nbins=30,
            title=f"Distribution of {distribution_metric}",
            marginal="box"
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No data is available for this metric under the current filters.")

    if len(available_yields) >= 2:
        st.subheader("Valuation relationship")
        x_metric, y_metric = st.columns(2)
        with x_metric:
            scatter_x = st.selectbox(
                "Horizontal axis",
                available_yields,
                index=0,
                key="market_scatter_x"
            )
        with y_metric:
            scatter_y = st.selectbox(
                "Vertical axis",
                available_yields,
                index=min(1, len(available_yields) - 1),
                key="market_scatter_y"
            )

        scatter_columns = [scatter_x, scatter_y]
        if "Ticker" in filtered.columns:
            scatter_columns.append("Ticker")
        if "Company" in filtered.columns:
            scatter_columns.append("Company")
        if "Sector" in filtered.columns:
            scatter_columns.append("Sector")

        scatter_data = filtered[scatter_columns].dropna(
            subset=[scatter_x, scatter_y]
        )
        if not scatter_data.empty:
            fig = px.scatter(
                scatter_data,
                x=scatter_x,
                y=scatter_y,
                color="Sector" if "Sector" in scatter_data.columns else None,
                hover_name="Company" if "Company" in scatter_data.columns else (
                    "Ticker" if "Ticker" in scatter_data.columns else None
                ),
                hover_data=["Ticker"] if "Ticker" in scatter_data.columns else None,
                title=f"{scatter_y} vs. {scatter_x}"
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No companies match both selected valuation measures.")

    st.subheader("Companies in the filtered universe")

    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True
    )


# ============================================================
# STOCK SCREENER
# ============================================================

elif page == "Stock Screener":

    st.title("Interactive Stock Screener")

    st.write("""
    Screen companies using valuation metrics and company
    characteristics. Use the filters in the left sidebar
    to narrow your results.
    """)

    st.metric("Companies matching your filters", len(filtered))

    st.subheader("Visual screening")

    screener_metric = st.selectbox(
        "Choose a valuation metric to chart",
        available_yields,
        key="screener_chart_metric"
    )
    chart_screen = filtered.dropna(subset=[screener_metric]).copy()
    if not chart_screen.empty:
        chart_screen = chart_screen.sort_values(
            screener_metric, ascending=False
        ).head(25)
        label_column = "Ticker" if "Ticker" in chart_screen.columns else None
        if label_column:
            fig = px.bar(
                chart_screen,
                x=label_column,
                y=screener_metric,
                color="Sector" if "Sector" in chart_screen.columns else None,
                hover_data=["Company"] if "Company" in chart_screen.columns else None,
                title=f"Top 25 filtered companies by {screener_metric}"
            )
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No companies match the current filters for this metric.")

    st.subheader("Screening results")

    if "Composite Rank" in ranked.columns:
        ranking_lookup = filtered_ranked[
            ["Ticker", "Composite Rank"]
        ].drop_duplicates("Ticker")

        screen_results = filtered.merge(
            ranking_lookup,
            on="Ticker",
            how="left"
        ) if "Ticker" in filtered.columns else filtered.copy()
    else:
        screen_results = filtered.copy()

    st.dataframe(
        screen_results,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Download screening results",
        screen_results.to_csv(index=False),
        file_name="equitylens_screening_results.csv",
        mime="text/csv"
    )


# ============================================================
# LONG / SHORT ANALYSIS
# ============================================================

elif page == "Long / Short Analysis":

    st.title("Long / Short Research Analysis")

    st.write("""
    This section identifies companies with relatively attractive
    and unattractive valuations based on their composite valuation
    rankings.
    """)

    if "Composite Rank" not in filtered_ranked.columns:
        st.error("Composite Rank is missing from the filtered dataset.")
        st.stop()

    if filtered_ranked.empty:
        st.info("No ranked companies match the current filters.")
        st.stop()

    long_cutoff = max(1, int(len(filtered_ranked) * 0.20))
    short_cutoff = max(1, int(np.ceil(len(filtered_ranked) * 0.80)))

    long_candidates = filtered_ranked[
        filtered_ranked["Composite Rank"] <= long_cutoff
    ].copy()

    short_candidates = filtered_ranked[
        filtered_ranked["Composite Rank"] >= short_cutoff
    ].copy()

    c1, c2 = st.columns(2)

    with c1:
        st.metric(
            "Potential LONG research candidates",
            len(long_candidates)
        )

    with c2:
        st.metric(
            "Potential SHORT research candidates",
            len(short_candidates)
        )

    st.divider()

    st.subheader("Long / short candidate comparison")
    long_chart = long_candidates.copy()
    short_chart = short_candidates.copy()
    long_chart["Research Group"] = "LONG"
    short_chart["Research Group"] = "SHORT"
    candidate_chart = pd.concat([long_chart, short_chart], ignore_index=True)
    if not candidate_chart.empty and "Composite Rank" in candidate_chart.columns:
        candidate_chart["Composite Rank"] = pd.to_numeric(
            candidate_chart["Composite Rank"], errors="coerce"
        )
        candidate_chart = candidate_chart.dropna(subset=["Composite Rank"])
        label = "Ticker" if "Ticker" in candidate_chart.columns else "Composite Rank"
        fig = px.bar(
            candidate_chart,
            x=label,
            y="Composite Rank",
            color="Research Group",
            hover_data=["Company"] if "Company" in candidate_chart.columns else None,
            title="Filtered LONG and SHORT research candidates"
        )
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(fig, use_container_width=True)

    tab1, tab2, tab3 = st.tabs([
        "LONG candidates",
        "SHORT candidates",
        "Investment methodology"
    ])

    with tab1:

        st.subheader("Relatively attractive valuations")

        st.write("""
        These companies rank in the top 20% of the composite
        valuation ranking. Their relatively higher yields suggest
        more earnings, operating earnings, free cash flow or
        gross profit relative to valuation.
        """)

        st.dataframe(
            long_candidates,
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "A high yield can indicate value, but further research "
            "is needed to assess business quality and financial risk."
        )

    with tab2:

        st.subheader("Relatively unattractive valuations")

        st.write("""
        These companies rank in the bottom 20% of the composite
        valuation ranking. Their relatively lower yields may
        indicate expensive valuations compared with other
        companies in the sample.
        """)

        st.dataframe(
            short_candidates,
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "These are short research candidates, not automatic "
            "sell or short recommendations. Low yields alone do "
            "not establish that a stock is overvalued."
        )

    with tab3:

        st.subheader("How the classifications work")

        st.markdown("""
        **LONG research candidates**

        - Top 20% of companies by composite rank.
        - Higher valuation yields are generally preferred.
        - Require further assessment of business quality,
          profitability, debt and future growth.

        **SHORT research candidates**

        - Bottom 20% of companies by composite rank.
        - Relatively lower valuation yields.
        - Require evidence of overvaluation, deteriorating
          fundamentals or other downside risks before considering
          a short thesis.

        **HOLD / WATCH**

        - Companies between the two ranking groups.
        - May have mixed valuation signals.
        - Require additional analysis before classification.
        """)

        st.subheader("Research limitations")

        st.write("""
        Valuation rankings are relative rather than absolute.
        Companies in different industries can have different
        financial structures and valuation characteristics.
        A company can appear expensive for good reasons, and a
        low valuation can reflect genuine financial distress.
        """)


# ============================================================
# VALUATION RANKINGS
# ============================================================

elif page == "Valuation Rankings":

    st.title("Composite Valuation Rankings")

    st.write("""
    Composite rankings combine the individual ranks of the
    four valuation measures. Companies with stronger yields
    receive better individual rankings.
    """)

    if "Composite Rank" not in filtered_ranked.columns:
        st.error("Composite Rank column is unavailable.")
        st.stop()

    display = filtered_ranked.sort_values("Composite Rank").copy()

    metric_choice = st.selectbox(
        "Explore ranking by",
        ["Composite Rank"] + available_yields
    )

    if metric_choice != "Composite Rank":
        display = display.sort_values(
            metric_choice,
            ascending=False
        )

    st.dataframe(
        display,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Top 20 composite rankings")

    top20 = filtered_ranked.nsmallest(20, "Composite Rank")

    fig = px.bar(
        top20,
        x="Ticker",
        y="Composite Rank",
        title="Top 20 Companies by Composite Rank",
        hover_data=["Company"] if "Company" in top20.columns else None
    )

    fig.update_yaxes(autorange="reversed")

    st.plotly_chart(fig, use_container_width=True)

    st.download_button(
        "Download valuation rankings",
        display.to_csv(index=False),
        file_name="equitylens_valuation_rankings.csv",
        mime="text/csv"
    )


# ============================================================
# COMPANY ANALYSIS
# ============================================================

elif page == "Company Analysis":

    st.title("Individual Company Analysis")

    if "Ticker" not in full.columns:
        st.error("Ticker field is missing.")
        st.stop()

    tickers = sorted(
        filtered["Ticker"].dropna().astype(str).unique()
    )

    if not tickers:
        st.info("No companies match the current sidebar filters. Adjust the filters to continue.")
        st.stop()

    ticker = st.selectbox(
        "Select a company",
        tickers
    )

    company = full[
        full["Ticker"].astype(str) == ticker
    ].iloc[0]

    st.subheader(company_name(company))

    if "Sector" in company.index:
        st.caption(f"Industry / Sector: {company['Sector']}")

    columns = st.columns(4)

    for i, metric in enumerate(available_yields):
        columns[i].metric(
            metric,
            format_yield(company[metric])
        )

    st.divider()

    st.subheader("Valuation profile")

    chart_data = pd.DataFrame({
        "Metric": available_yields,
        "Yield": [company[m] for m in available_yields]
    }).dropna()

    if not chart_data.empty:
        fig = px.bar(
            chart_data,
            x="Metric",
            y="Yield",
            title=f"Valuation Profile: {ticker}"
        )

        st.plotly_chart(fig, use_container_width=True)

    match = filtered_ranked[
        filtered_ranked["Ticker"].astype(str) == ticker
    ] if "Ticker" in filtered_ranked.columns else pd.DataFrame()

    if not match.empty:
        rank = match.iloc[0]["Composite Rank"]
        st.metric("Composite valuation rank", int(rank))

        st.write(
            "**Research classification:**",
            classify_company(match.iloc[0])
        )

    st.subheader("Compare this company with the filtered universe")
    comparison_metric = st.selectbox(
        "Select comparison metric",
        available_yields,
        key="company_comparison_metric"
    )
    comparison_data = filtered.dropna(subset=[comparison_metric]).copy()
    if not comparison_data.empty:
        comparison_data = comparison_data.sort_values(
            comparison_metric, ascending=False
        )
        comparison_data["Selected company"] = np.where(
            comparison_data["Ticker"].astype(str) == ticker,
            "Selected company",
            "Other companies"
        )
        fig = px.histogram(
            comparison_data,
            x=comparison_metric,
            color="Selected company",
            nbins=30,
            title=f"{ticker}: {comparison_metric} vs. filtered universe"
        )
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Company data")

    st.dataframe(
        company.to_frame("Value"),
        use_container_width=True
    )


# ============================================================
# HISTORICAL ACCOUNTING ANALYSIS
# ============================================================

elif page == "Historical Accounting":

    st.title("Historical Accounting Analysis")

    st.write("""
    Examine the accounting characteristics of the 50 anonymous
    companies in the Class 9 student workbook.
    """)

    st.info(
        "Company identities remain anonymous. Do not attempt "
        "to identify the companies before the instructor's reveal."
    )

    st.metric("Historical companies", len(historical))

    st.subheader("Historical accounting dataset")

    st.dataframe(
        historical,
        use_container_width=True,
        hide_index=True
    )

    ratio_options = [
        "GP / ending assets",
        "STA / ending assets",
        "ROA / opening assets",
        "CFO / opening assets",
        "Gross margin",
        "Liabilities / ending assets",
        "Asset growth"
    ]

    ratios = [
        col for col in ratio_options if col in historical.columns
    ]

    if ratios:

        selected_ratio = st.selectbox(
            "Select accounting measure",
            ratios
        )

        chart_data = historical[
            ["ID", selected_ratio]
        ].dropna()

        fig = px.bar(
            chart_data,
            x="ID",
            y=selected_ratio,
            title=f"{selected_ratio} by Anonymous Company"
        )

        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Accounting ratio interpretation")

    st.markdown("""
    - **GP / ending assets:** Higher values can indicate stronger
      gross profitability relative to assets.
    - **STA / ending assets:** Lower values can indicate less
      accrual-based earnings.
    - **ROA / opening assets:** Higher values indicate stronger
      net income relative to opening assets.
    - **CFO / opening assets:** Higher values indicate stronger
      operating cash flow relative to opening assets.
    - **Gross margin:** Helps assess gross profitability, with
      business-model differences considered.
    - **Liabilities / ending assets:** Higher values require
      careful assessment of financial obligations.
    - **Asset growth:** Rapid growth should be examined alongside
      profitability and cash generation.
    """)


# ============================================================
# BACKTESTING
# ============================================================

elif page == "Backtesting":

    from datetime import date, timedelta

    st.title("EquityLens Strategy Backtester")
    st.write("Build a valuation-based portfolio from the S&P 500 company dataset, download adjusted historical prices, and compare its performance with the S&P 500 ETF (SPY).")

    st.info(
        "Important methodology note: the valuation ranks in the current CSV are today's snapshot. "
        "This tool replays those current rankings over a historical price period. It is a real "
        "price-return calculation, but it is not yet a point-in-time fundamental backtest and "
        "may contain look-ahead and survivorship bias. Do not interpret it as proof that the "
        "strategy could have been implemented historically."
    )

    if "Ticker" not in filtered.columns:
        st.error("The company dataset needs a Ticker column to run a market backtest.")
        st.stop()

    # The backtest uses the companies remaining in the main screener filters.
    bt_universe = filtered.copy()
    bt_universe["Ticker"] = bt_universe["Ticker"].astype(str).str.strip().str.upper()
    bt_universe = bt_universe[bt_universe["Ticker"].ne("")]
    bt_universe = bt_universe.drop_duplicates(subset=["Ticker"])

    strategy_options = [
        "Earnings Yield",
        "Enterprise Yield",
        "FCF Yield",
        "Gross Profits Yield",
        "Composite Valuation"
    ]
    strategy_options = [x for x in strategy_options if x == "Composite Valuation" or x in bt_universe.columns]

    if not strategy_options:
        st.error("No supported valuation metrics are available in the company dataset.")
        st.stop()

    st.subheader("1. Configure your strategy")
    a, b, c = st.columns(3)
    with a:
        strategy = st.selectbox("Valuation strategy", strategy_options)
    with b:
        portfolio_size = st.selectbox("Number of stocks", [10, 20, 30, 50], index=1)
    with c:
        weighting = st.selectbox("Portfolio weighting", ["Equal weighted"])

    if strategy == "Composite Valuation":
        if "Composite Rank" in ranked.columns:
            rank_source = ranked[["Ticker", "Composite Rank"]].copy()
            rank_source["Ticker"] = rank_source["Ticker"].astype(str).str.upper()
            bt_universe = bt_universe.merge(rank_source, on="Ticker", how="left")
            bt_universe = bt_universe.dropna(subset=["Composite Rank"]).sort_values("Composite Rank")
        else:
            st.error("Composite Rank is missing from equitylens_ranked.csv.")
            st.stop()
    else:
        bt_universe[strategy] = pd.to_numeric(bt_universe[strategy], errors="coerce")
        bt_universe = bt_universe.dropna(subset=[strategy]).sort_values(strategy, ascending=False)

    eligible_count = len(bt_universe)
    if eligible_count < 2:
        st.warning("Your current screener filters leave too few companies. Clear some sidebar filters and try again.")
        st.stop()

    max_size = min(portfolio_size, eligible_count)
    candidate_universe = bt_universe.head(min(100, eligible_count)).copy()
    holdings = candidate_universe.head(max_size).copy()

    st.caption(f"{eligible_count} companies are eligible under your current sidebar filters. The portfolio selects the top {len(holdings)} based on the chosen valuation strategy.")
    st.dataframe(
        holdings[[c for c in ["Ticker", "Company", "Sector", strategy if strategy != "Composite Valuation" else "Composite Rank"] if c in holdings.columns]],
        use_container_width=True,
        hide_index=True
    )

    st.subheader("2. Choose the historical test period")
    d1, d2 = st.columns(2)
    with d1:
        start_date = st.date_input("Start date", value=date(2020, 1, 1), min_value=date(2000, 1, 1), max_value=date.today() - timedelta(days=2))
    with d2:
        end_date = st.date_input("End date", value=date.today() - timedelta(days=1), min_value=date(2000, 1, 2), max_value=date.today() - timedelta(days=1))

    initial_investment = st.number_input("Initial investment (USD)", min_value=100.0, value=10000.0, step=1000.0)

    st.caption("Benchmark: SPY, used as a widely followed S&P 500 ETF proxy. Prices are adjusted for splits and distributions by yfinance's auto-adjusted price series. No trading fees, taxes, slippage, or rebalancing are included.")

    run_backtest = st.button("Run backtest", type="primary", use_container_width=True)

    if run_backtest:
        if start_date >= end_date:
            st.error("The end date must be later than the start date.")
        elif len(holdings) < 2:
            st.error("At least two eligible holdings are required.")
        else:
            try:
                import yfinance as yf
            except ImportError:
                st.error("The yfinance package is missing. Add yfinance to requirements.txt and redeploy the app.")
                st.stop()

            tickers = holdings["Ticker"].astype(str).tolist()
            download_tickers = list(dict.fromkeys(tickers + ["SPY"]))

            @st.cache_data(ttl=3600, show_spinner=False)
            def download_backtest_prices(symbols, start, end):
                import yfinance as yf
                prices = yf.download(
                    tickers=list(symbols),
                    start=start,
                    end=end,
                    auto_adjust=True,
                    progress=False,
                    group_by="ticker",
                    threads=True
                )
                if prices is None or prices.empty:
                    return pd.DataFrame()
                if isinstance(prices.columns, pd.MultiIndex):
                    if "Close" in prices.columns.get_level_values(0):
                        close = prices["Close"]
                    elif "Close" in prices.columns.get_level_values(1):
                        close = prices.xs("Close", axis=1, level=1)
                    else:
                        return pd.DataFrame()
                else:
                    if "Close" not in prices.columns:
                        return pd.DataFrame()
                    close = prices[["Close"]].rename(columns={"Close": symbols[0]})
                if isinstance(close, pd.Series):
                    close = close.to_frame()
                close.columns = [str(c).upper() for c in close.columns]
                return close

            with st.spinner(f"Downloading adjusted historical prices for {len(download_tickers)} symbols. This may take a minute..."):
                price_data = download_backtest_prices(
                    tuple(download_tickers),
                    str(start_date),
                    str(end_date + timedelta(days=1))
                )

            if price_data.empty or "SPY" not in price_data.columns:
                st.error("Historical prices could not be retrieved. Try a shorter date range or run the app again later.")
            else:
                available = [t for t in tickers if t in price_data.columns]
                # Require a usable price close to the beginning and at the end of the test.
                valid = []
                for ticker in available:
                    series = price_data[ticker].dropna()
                    if len(series) >= 2 and (series.index[0].date() - start_date).days <= 7:
                        valid.append(ticker)

                benchmark = price_data["SPY"].dropna()
                if not valid or len(benchmark) < 2:
                    st.error("There are not enough complete price histories for this period. Try a more recent start date or a smaller portfolio.")
                else:
                    prices = price_data[valid + ["SPY"]].copy().dropna(how="all")
                    prices = prices.ffill().dropna()
                    valid = [t for t in valid if t in prices.columns and prices[t].notna().all()]
                    if not valid or "SPY" not in prices.columns:
                        st.error("The selected securities do not have overlapping price histories with the benchmark.")
                    else:
                        portfolio_prices = prices[valid]
                        normalized = portfolio_prices.div(portfolio_prices.iloc[0])
                        portfolio_growth = normalized.mean(axis=1) * initial_investment
                        benchmark_growth = prices["SPY"] / prices["SPY"].iloc[0] * initial_investment
                        growth = pd.DataFrame({"EquityLens Strategy": portfolio_growth, "S&P 500 (SPY)": benchmark_growth})
                        daily_returns = growth.pct_change().dropna()

                        def performance_stats(series):
                            total_return = float(series.iloc[-1] / series.iloc[0] - 1)
                            elapsed_days = max((series.index[-1] - series.index[0]).days, 1)
                            cagr = float((series.iloc[-1] / series.iloc[0]) ** (365.25 / elapsed_days) - 1)
                            rets = series.pct_change().dropna()
                            volatility = float(rets.std() * np.sqrt(252)) if len(rets) > 1 else np.nan
                            sharpe = float((rets.mean() / rets.std()) * np.sqrt(252)) if len(rets) > 1 and rets.std() != 0 else np.nan
                            drawdown = series / series.cummax() - 1
                            max_dd = float(drawdown.min())
                            return {"Total return": total_return, "CAGR": cagr, "Annualized volatility": volatility, "Sharpe ratio (0% risk-free)": sharpe, "Maximum drawdown": max_dd, "Ending value": float(series.iloc[-1])}

                        strategy_stats = performance_stats(growth["EquityLens Strategy"])
                        benchmark_stats = performance_stats(growth["S&P 500 (SPY)"])

                        st.success(f"Backtest completed using {len(valid)} holdings and {len(prices):,} trading observations.")
                        st.subheader("3. Performance results")
                        m1, m2, m3, m4 = st.columns(4)
                        m1.metric("Strategy total return", f"{strategy_stats['Total return']:.2%}")
                        m2.metric("S&P 500 total return", f"{benchmark_stats['Total return']:.2%}")
                        m3.metric("Strategy ending value", f"${strategy_stats['Ending value']:,.0f}")
                        m4.metric("Excess return", f"{strategy_stats['Total return'] - benchmark_stats['Total return']:.2%}")

                        growth_chart = px.line(growth, title="Growth of the Initial Investment", labels={"value": "Portfolio value (USD)", "index": "Date"})
                        st.plotly_chart(growth_chart, use_container_width=True)

                        drawdown_data = growth.div(growth.cummax()).sub(1).reset_index().melt(id_vars=growth.index.name or "Date", var_name="Portfolio", value_name="Drawdown")
                        date_col = drawdown_data.columns[0]
                        drawdown_chart = px.line(drawdown_data, x=date_col, y="Drawdown", color="Portfolio", title="Portfolio Drawdown")
                        st.plotly_chart(drawdown_chart, use_container_width=True)

                        stats_table = pd.DataFrame([strategy_stats, benchmark_stats], index=["EquityLens Strategy", "S&P 500 (SPY)"]).T
                        st.dataframe(stats_table.style.format({c: ("${:,.2f}" if c == "Ending value" else "{:.2%}" if c in ["Total return", "CAGR", "Annualized volatility", "Maximum drawdown"] else "{:.2f}") for c in stats_table.columns}), use_container_width=True)

                        st.subheader("Portfolio holdings")
                        st.write("Equal-weighted buy-and-hold portfolio. Weights are set at the beginning and are not rebalanced.")
                        st.dataframe(pd.DataFrame({"Ticker": valid, "Initial weight": [1 / len(valid)] * len(valid)}), use_container_width=True, hide_index=True)

                        st.caption("Interpretation: this test measures the historical price path of a portfolio selected using the valuation snapshot currently in EquityLens. The results are descriptive, not point-in-time evidence of historical strategy performance.")

    else:
        st.info("Choose your strategy and dates, then select **Run backtest** to calculate historical portfolio performance and compare it with SPY.")

    st.divider()
    st.subheader("What this backtest does and does not establish")
    st.markdown("""
    - **Does:** constructs a portfolio from the selected valuation ranking, downloads adjusted historical prices, calculates buy-and-hold portfolio value, and compares it with SPY.
    - **Does not yet:** reconstruct historical S&P 500 membership or historical financial ratios as they were publicly available on each formation date. That requires point-in-time fundamentals and constituent histories to remove look-ahead and survivorship bias.
    - **Next research upgrade:** use dated financial statements with a conservative reporting lag, historical constituents, and scheduled rebalancing to create a defensible point-in-time value-strategy backtest.
    """)


# -------------------- FOOTER --------------------

st.divider()

st.caption(
    "EQUITYLENS | Interactive Equity Valuation & Financial Analysis"
)

st.caption(
    "Sidebar filters update the market, screener, ranking, long/short, "
    "and company-analysis views. Historical anonymous-company analysis "
    "remains separate. Educational research only, not individualized investment advice."
)
