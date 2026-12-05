
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="EquityLens | Financial Analysis",
    page_icon="📊",
    layout="wide"
)

st.markdown("""
<style>
    .main {background-color: #0e1117;}
    [data-testid="stMetric"] {
        background-color: #1b2330;
        padding: 15px;
        border-radius: 10px;
    }
    h1, h2, h3 {color: #e8edf5;}
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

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
except Exception as e:
    st.error("Unable to load the CSV files. Make sure all three files are in the same GitHub folder as app.py.")
    st.exception(e)
    st.stop()


# --------------------------------------------------
# CLEAN DATA
# --------------------------------------------------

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

historical = historical.replace("n.a.", np.nan)

for col in historical.columns:
    if col != "ID":
        historical[col] = pd.to_numeric(
            historical[col], errors="coerce"
        )

# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------

st.sidebar.title("📊 EquityLens")
st.sidebar.caption("Financial Analysis & Stock Screening")

page = st.sidebar.radio(
    "Navigation",
    [
        "Market Overview",
        "Stock Screener",
        "Valuation Rankings",
        "Company Analysis",
        "Historical Analysis",
        "Backtesting"
    ]
)

st.sidebar.divider()
st.sidebar.caption("EquityLens | Financial Analysis Project")


# --------------------------------------------------
# MARKET OVERVIEW
# --------------------------------------------------

if page == "Market Overview":

    st.title("EquityLens")
    st.subheader("Market Overview")
    st.write(
        "Explore company valuation, financial performance "
        "and relative value opportunities across the selected universe."
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Companies in Universe", f"{len(full):,}")
    c2.metric("Ranked Companies", f"{len(ranked):,}")

    if "Sector" in full.columns:
        c3.metric("Sectors", full["Sector"].nunique())
    else:
        c3.metric("Sectors", "N/A")

    if "Composite Rank" in ranked.columns:
        c4.metric(
            "Top Ranked Company",
            str(ranked.iloc[0].get("Ticker", "N/A"))
        )
    else:
        c4.metric("Top Ranked Company", "N/A")

    st.divider()

    st.subheader("Valuation Yield Overview")

    available_yields = [
        c for c in yield_columns if c in full.columns
    ]

    if available_yields:
        averages = full[available_yields].mean().reset_index()
        averages.columns = ["Valuation Metric", "Average Yield"]

        fig = px.bar(
            averages,
            x="Valuation Metric",
            y="Average Yield",
            title="Average Valuation Yields Across Companies",
            color="Valuation Metric"
        )
        st.plotly_chart(fig, use_container_width=True)

    if "Sector" in full.columns and available_yields:
        st.subheader("Valuation by Sector")

        sector_data = full.groupby("Sector")[available_yields].mean().reset_index()

        selected_metric = st.selectbox(
            "Select valuation metric",
            available_yields
        )

        fig = px.bar(
            sector_data,
            x="Sector",
            y=selected_metric,
            title=f"{selected_metric} by Sector"
        )
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Highest Composite Rankings")

    if "Composite Rank" in ranked.columns:
        st.dataframe(
            ranked.head(10),
            use_container_width=True,
            hide_index=True
        )


# --------------------------------------------------
# STOCK SCREENER
# --------------------------------------------------

elif page == "Stock Screener":

    st.title("Stock Screener")
    st.write(
        "Filter companies using valuation yields and financial characteristics."
    )

    filtered = full.copy()

    if "Sector" in filtered.columns:
        sectors = sorted(filtered["Sector"].dropna().unique().tolist())

        selected_sectors = st.multiselect(
            "Select sectors",
            sectors,
            default=sectors
        )

        filtered = filtered[
            filtered["Sector"].isin(selected_sectors)
        ]

    if "Ticker" in filtered.columns:
        search = st.text_input("Search by ticker or company name")

        if search:
            mask = filtered["Ticker"].astype(str).str.contains(
                search, case=False, na=False
            )

            if "Company" in filtered.columns:
                mask |= filtered["Company"].astype(str).str.contains(
                    search, case=False, na=False
                )

            filtered = filtered[mask]

    st.subheader("Valuation Filters")

    for col in yield_columns:
        if col in filtered.columns:
            values = filtered[col].dropna()

            if not values.empty:
                min_val = float(values.min())
                max_val = float(values.max())

                low, high = st.slider(
                    f"{col} range",
                    min_value=min_val,
                    max_value=max_val,
                    value=(min_val, max_val),
                    key=f"filter_{col}"
                )

                filtered = filtered[
                    filtered[col].between(low, high)
                ]

    st.metric("Companies Matching Filters", len(filtered))

    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Download Screened Companies",
        filtered.to_csv(index=False),
        file_name="equitylens_screened_companies.csv",
        mime="text/csv"
    )


# --------------------------------------------------
# VALUATION RANKINGS
# --------------------------------------------------

elif page == "Valuation Rankings":

    st.title("Composite Value Rankings")

    st.write(
        "Companies are ranked across four valuation measures. "
        "The composite ranking combines individual metric ranks."
    )

    if "Composite Rank" not in ranked.columns:
        st.error("Composite Rank column is missing from the ranked dataset.")
        st.stop()

    sort_order = st.radio(
        "Ranking order",
        ["Highest value ranking", "Lowest value ranking"],
        horizontal=True
    )

    display_data = ranked.sort_values(
        "Composite Rank",
        ascending=(sort_order == "Highest value ranking")
    )

    st.subheader("Company Rankings")

    st.dataframe(
        display_data,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Top 20 Companies")

    top20 = ranked.sort_values("Composite Rank").head(20)

    fig = px.bar(
        top20,
        x="Ticker",
        y="Composite Rank",
        title="Top 20 Composite Value Rankings",
        hover_data=["Company"] if "Company" in top20.columns else None
    )

    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(fig, use_container_width=True)

    st.download_button(
        "Download Complete Rankings",
        ranked.to_csv(index=False),
        file_name="equitylens_rankings.csv",
        mime="text/csv"
    )


# --------------------------------------------------
# COMPANY ANALYSIS
# --------------------------------------------------

elif page == "Company Analysis":

    st.title("Company Financial Analysis")

    if "Ticker" not in full.columns:
        st.error("Ticker column is missing.")
        st.stop()

    tickers = sorted(full["Ticker"].dropna().astype(str).unique())

    selected_ticker = st.selectbox(
        "Select a company",
        tickers
    )

    company = full[
        full["Ticker"].astype(str) == selected_ticker
    ].iloc[0]

    st.subheader(
        str(company.get("Company", selected_ticker))
    )

    if "Sector" in company.index:
        st.caption(f"Sector: {company['Sector']}")

    cols = st.columns(4)

    for i, metric in enumerate(yield_columns):
        if metric in full.columns:
            value = company.get(metric, np.nan)

            if pd.notna(value):
                cols[i].metric(metric, f"{value:.2%}")
            else:
                cols[i].metric(metric, "N/A")

    st.divider()

    st.subheader("Valuation Profile")

    company_yields = pd.DataFrame({
        "Metric": [
            c for c in yield_columns if c in full.columns
        ],
        "Yield": [
            company[c] for c in yield_columns if c in full.columns
        ]
    })

    company_yields["Yield"] = pd.to_numeric(
        company_yields["Yield"], errors="coerce"
    )

    company_yields = company_yields.dropna()

    if not company_yields.empty:
        fig = px.bar(
            company_yields,
            x="Metric",
            y="Yield",
            title="Company Valuation Yields"
        )
        st.plotly_chart(fig, use_container_width=True)

    if "Composite Rank" in ranked.columns:
        match = ranked[
            ranked["Ticker"].astype(str) == selected_ticker
        ]

        if not match.empty:
            st.metric(
                "Composite Rank",
                int(match.iloc[0]["Composite Rank"])
            )

    st.subheader("Company Data")
    st.dataframe(
        company.to_frame("Value"),
        use_container_width=True
    )


# --------------------------------------------------
# HISTORICAL ACCOUNTING ANALYSIS
# --------------------------------------------------

elif page == "Historical Analysis":

    st.title("Historical Accounting Analysis")

    st.write(
        "Analysis of 50 anonymous companies using historical "
        "accounting information available before July 1, 2024."
    )

    st.info(
        "Company identities remain anonymous. Historical returns "
        "must not be entered until the instructor's reveal."
    )

    st.metric(
        "Historical Companies",
        len(historical)
    )

    st.subheader("Accounting Ratios")

    st.dataframe(
        historical,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    ratio_options = [
        "GP / ending assets",
        "STA / ending assets",
        "ROA / opening assets",
        "CFO / opening assets",
        "Gross margin",
        "Liabilities / ending assets",
        "Asset growth"
    ]

    available_ratios = [
        c for c in ratio_options if c in historical.columns
    ]

    selected_ratio = st.selectbox(
        "Choose an accounting ratio",
        available_ratios
    )

    chart_data = historical[["ID", selected_ratio]].dropna()

    fig = px.bar(
        chart_data,
        x="ID",
        y=selected_ratio,
        title=f"{selected_ratio} by Anonymous Company"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Historical Portfolio Selection")

    st.write(
        "The classroom exercise uses five distinct companies "
        "with positive portfolio weights totaling 100%."
    )

    directions = {
        "GP / ending assets": True,
        "STA / ending assets": False,
        "ROA / opening assets": True,
        "CFO / opening assets": True
    }

    scoring_ratios = [
        c for c in directions if c in historical.columns
    ]

    weights = {
        "GP / ending assets": 1,
        "STA / ending assets": 1,
        "ROA / opening assets": 1,
        "CFO / opening assets": 1
    }

    if scoring_ratios:
        selection = historical[["ID"] + scoring_ratios].copy()

        rank_columns = []

        for col in scoring_ratios:
            rank_col = col + " Rank"

            selection[rank_col] = selection[col].rank(
                ascending=not directions[col],
                method="average"
            )

            rank_columns.append(rank_col)

        selection["Total Rank"] = selection[rank_columns].sum(axis=1)

        selection["Composite Rank"] = selection[
            "Total Rank"
        ].rank(method="min").astype("Int64")

        selection = selection.sort_values("Composite Rank")

        st.write("Best-ranked companies based on the four primary accounting signals:")

        st.dataframe(
            selection.head(10),
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "This is a screening aid, not an automatic investment recommendation. "
            "Review missing data and business-model comparability."
        )


# --------------------------------------------------
# BACKTESTING
# --------------------------------------------------

elif page == "Backtesting":

    st.title("Historical Portfolio Backtesting")

    st.write(
        "Evaluate a long-only portfolio using the historical "
        "accounting data and the course's fixed holding period."
    )

    st.subheader("Backtest Parameters")

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Formation Date", "July 1, 2024")

    with col2:
        st.metric("Holding Period End", "June 30, 2025")

    st.divider()

    st.subheader("Portfolio Construction")

    st.write(
        "Select five distinct anonymous companies and assign "
        "positive weights that add up to 100%."
    )

    ids = historical["ID"].dropna().astype(str).tolist()

    picks = st.multiselect(
        "Choose five companies",
        ids,
        max_selections=5
    )

    if len(picks) == 5:

        st.write("Assign portfolio weights:")

        weights = {}

        for company_id in picks:
            weights[company_id] = st.number_input(
                f"Weight for {company_id} (%)",
                min_value=1,
                max_value=100,
                value=20,
                key=f"weight_{company_id}"
            )

        total_weight = sum(weights.values())

        st.metric("Total Portfolio Weight", f"{total_weight}%")

        if total_weight == 100:
            st.success("Portfolio weights are valid.")
        else:
            st.warning("Adjust the weights so they total exactly 100%.")

        selected_rows = historical[
            historical["ID"].astype(str).isin(picks)
        ].copy()

        st.dataframe(
            selected_rows,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("Select five companies to construct your portfolio.")

    st.divider()

    st.subheader("Portfolio Performance")

    st.warning(
        "Returns are intentionally not calculated yet. "
        "The assignment requires the five company returns and "
        "benchmark return to be entered only after the instructor's reveal."
    )

    st.write(
        "Once the verified returns are available, the portfolio "
        "holding-period return will be calculated as:"
    )

    st.latex(
        r"R_p = \sum_{i=1}^{5} w_i R_i"
    )

    st.write(
        "Ending portfolio value = Initial investment × (1 + portfolio return)."
    )

    st.metric("Initial Portfolio Value", "$1,000,000 USD")

    st.caption(
        "The exercise uses USD dividend- and split-adjusted "
        "close-to-close returns, without fees, taxes or rebalancing."
    )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "EquityLens | Financial Analysis & Stock Screening | "
    "Educational project. Data availability and comparability "
    "limitations apply. Not investment advice."
)
