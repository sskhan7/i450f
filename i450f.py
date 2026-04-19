# ============================================================
# INFO 450 Final Project — Part IV: Streamlit App
# Career Earnings and Work-Life Analysis
# Authors: [Your Names Here]
# ============================================================

import streamlit as st
import pandas as pd
import plotly.express as px

# ── Page configuration ──────────────────────────────────────
st.set_page_config(
    page_title="Career Earnings Explorer",
    page_icon="💼",
    layout="wide"
)

# ── Custom CSS for a polished look ───────────────────────────
st.markdown("""
    <style>
        /* Slightly soften the default header */
        h1 { color: #1a3c6e; }
        h2, h3 { color: #2c5282; }
        /* Metric card styling */
        [data-testid="metric-container"] {
            background-color: #f0f4ff;
            border: 1px solid #d0dcf0;
            border-radius: 8px;
            padding: 12px;
        }
    </style>
""", unsafe_allow_html=True)


# ── Load and clean data ──────────────────────────────────────
@st.cache_data   # cache so data only loads once — speeds up the app
def load_data():
    """
    Load all three source files, apply the same cleaning and
    feature-engineering steps used in the Jupyter notebook,
    and return a single analysis-ready DataFrame.
    """
    # --- 1. Load raw files ---
    df  = pd.read_csv("IPUMS.csv")
    occ = pd.read_csv("Occupation Codes.csv")
    edu = pd.read_excel("Education.xlsx")

    # --- 2. Filter to employed, working-age adults (same as notebook) ---
    df = df[df["AGE"].between(18, 65)].copy()
    df = df[df["OCC"] != 0]                   # must have an occupation
    df = df[df["INCWAGE"] > 0]                # must earn wages
    df = df[df["INCWAGE"] < 99999999]         # remove invalid sentinel codes
    df = df[df["UHRSWORKT"].between(1, 99)]   # valid hours (99 = N/A in IPUMS)
    df = df[df["WKSWORK1"].between(1, 52)]    # must have worked some weeks

    # --- 3. Merge occupation descriptions ---
    occ = occ[["OCC Code", "Occupation Title", "Major Category"]].copy()
    occ["OCC"] = pd.to_numeric(occ["OCC Code"], errors="coerce")
    occ = occ.dropna(subset=["OCC"])
    occ["OCC"] = occ["OCC"].astype(int)
    df = df.merge(occ[["OCC", "Occupation Title", "Major Category"]],
                  on="OCC", how="left")

    # --- 4. Merge education labels ---
    edu = edu[["Value", "Label"]].rename(
        columns={"Value": "EDUC", "Label": "EducationLabel"}
    )
    df = df.merge(edu, on="EDUC", how="left")

    # --- 5. Feature engineering (mirrors the notebook) ---
    df["HighEarner"]       = (df["INCWAGE"] > df["INCWAGE"].median()).astype(int)
    df["HourlyEfficiency"] = df["INCWAGE"] / (df["WKSWORK1"] * df["UHRSWORKT"])
    df["EdWorkIntensity"]  = df["EDUC"] * df["UHRSWORKT"]

    # --- 6. Map numeric SEX codes to readable labels ---
    df["Gender"] = df["SEX"].map({1: "Male", 2: "Female"})

    return df


# ── Title and intro ──────────────────────────────────────────
st.title("💼 Career Earnings & Work-Life Analysis")
st.markdown(
    "Explore how **occupation**, **education**, and **hours worked** "
    "relate to annual income — using 2023 IPUMS Census microdata."
)
st.markdown("**Authors:** [Name 1], [Name 2], [Name 3]")
st.divider()

# ── Load data (show spinner while loading) ───────────────────
with st.spinner("Loading census data…"):
    df = load_data()


# ════════════════════════════════════════════════════════════
# SIDEBAR — Interactive Widget
# The widget lets the user pick which occupation categories
# to include, which updates BOTH charts automatically.
# ════════════════════════════════════════════════════════════
st.sidebar.header("🔍 Filter the Data")
st.sidebar.markdown("Select one or more **occupation categories** to explore.")

# Build the list of available categories, dropping any NaN values
all_categories = sorted(df["Major Category"].dropna().unique().tolist())

# Multiselect widget — this is the required "one widget" for Part IV
selected_categories = st.sidebar.multiselect(
    label="Occupation Category",
    options=all_categories,
    default=all_categories,    # start with everything selected
    help="Deselect a category to remove it from both charts."
)

# If the user clears all selections, show a warning and stop
if not selected_categories:
    st.sidebar.warning("Please select at least one category.")
    st.stop()

# Filter the master dataframe based on the sidebar selection
filtered_df = df[df["Major Category"].isin(selected_categories)].copy()

st.sidebar.divider()
st.sidebar.metric("Rows shown", f"{len(filtered_df):,}")
st.sidebar.metric("Occupation categories", len(selected_categories))


# ════════════════════════════════════════════════════════════
# SUMMARY METRICS — Quick snapshot at the top
# ════════════════════════════════════════════════════════════
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Median Annual Income",
        f"${filtered_df['INCWAGE'].median():,.0f}"
    )
with col2:
    st.metric(
        "Mean Annual Income",
        f"${filtered_df['INCWAGE'].mean():,.0f}"
    )
with col3:
    st.metric(
        "Avg Hours / Week",
        f"{filtered_df['UHRSWORKT'].mean():.1f} hrs"
    )
with col4:
    pct_high = filtered_df["HighEarner"].mean() * 100
    st.metric(
        "High Earners",
        f"{pct_high:.1f}%"
    )

st.divider()


# ════════════════════════════════════════════════════════════
# CHART 1 — Average Annual Income by Occupation Category
# (Horizontal bar chart, sorted highest to lowest)
# ════════════════════════════════════════════════════════════
st.subheader("📊 Chart 1: Average Annual Income by Occupation Category")
st.markdown(
    "This chart shows which career fields pay the most on average. "
    "Use the sidebar to add or remove categories."
)

# Compute average income per category and sort
income_by_occ = (
    filtered_df
    .groupby("Major Category")["INCWAGE"]
    .mean()
    .reset_index()
    .rename(columns={"INCWAGE": "Avg Annual Income"})
    .sort_values("Avg Annual Income", ascending=True)   # ascending for horizontal bar
)

fig1 = px.bar(
    income_by_occ,
    x="Avg Annual Income",
    y="Major Category",
    orientation="h",                          # horizontal makes long labels readable
    color="Avg Annual Income",
    color_continuous_scale="Blues",
    text_auto="$.3s",                         # format labels like "$85.3k"
    labels={"Avg Annual Income": "Avg Annual Income ($)"},
    height=420
)
fig1.update_layout(
    xaxis_tickprefix="$",
    xaxis_tickformat=",",
    coloraxis_showscale=False,                # hide color bar (redundant with axis)
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=10, r=30, t=20, b=40)
)
fig1.update_traces(textposition="outside")

st.plotly_chart(fig1, use_container_width=True)


# ════════════════════════════════════════════════════════════
# CHART 2 — Average Hours Worked vs. Average Income
# (Scatter plot, one dot per occupation category)
# Shows the work-life balance trade-off across careers
# ════════════════════════════════════════════════════════════
st.subheader("⏱️ Chart 2: Hours Worked vs. Income by Occupation Category")
st.markdown(
    "Each dot represents an occupation category. Categories toward the "
    "**top-left** earn more while working fewer hours — better work-life balance. "
    "Categories toward the **bottom-right** work long hours for lower pay."
)

# Compute both averages per category at once
hours_income = (
    filtered_df
    .groupby("Major Category")
    .agg(
        Avg_Hours=("UHRSWORKT", "mean"),
        Avg_Income=("INCWAGE", "mean"),
        Count=("INCWAGE", "count")           # bubble size = number of workers
    )
    .reset_index()
)

fig2 = px.scatter(
    hours_income,
    x="Avg_Hours",
    y="Avg_Income",
    size="Count",                             # bigger bubble = more workers in data
    color="Major Category",
    text="Major Category",
    labels={
        "Avg_Hours":  "Avg Hours Worked Per Week",
        "Avg_Income": "Avg Annual Income ($)",
        "Count":      "Workers in Sample"
    },
    height=500
)
fig2.update_traces(
    textposition="top center",
    marker=dict(opacity=0.75, line=dict(width=1, color="white"))
)
fig2.update_layout(
    yaxis_tickprefix="$",
    yaxis_tickformat=",",
    showlegend=False,                         # labels on dots make legend redundant
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=10, r=10, t=20, b=40)
)

st.plotly_chart(fig2, use_container_width=True)


# ════════════════════════════════════════════════════════════
# OPTIONAL DETAIL TABLE — expandable so it doesn't crowd the app
# ════════════════════════════════════════════════════════════
with st.expander("📋 View Summary Table (click to expand)"):
    summary = (
        filtered_df
        .groupby("Major Category")
        .agg(
            Workers=("INCWAGE", "count"),
            Avg_Income=("INCWAGE", "mean"),
            Median_Income=("INCWAGE", "median"),
            Avg_Hours=("UHRSWORKT", "mean"),
            Pct_HighEarner=("HighEarner", "mean")
        )
        .reset_index()
    )
    # Format columns for readability
    summary["Avg_Income"]      = summary["Avg_Income"].map("${:,.0f}".format)
    summary["Median_Income"]   = summary["Median_Income"].map("${:,.0f}".format)
    summary["Avg_Hours"]       = summary["Avg_Hours"].map("{:.1f} hrs".format)
    summary["Pct_HighEarner"]  = (summary["Pct_HighEarner"] * 100).map("{:.1f}%".format)
    summary = summary.rename(columns={
        "Major Category":   "Occupation Category",
        "Workers":          "Workers in Sample",
        "Avg_Income":       "Avg Annual Income",
        "Median_Income":    "Median Annual Income",
        "Avg_Hours":        "Avg Hrs/Week",
        "Pct_HighEarner":   "% High Earners"
    })
    st.dataframe(summary, use_container_width=True, hide_index=True)


# ── Footer ───────────────────────────────────────────────────
st.divider()
st.caption(
    "Data source: IPUMS CPS Census Microdata (2023). "
    "Analysis conducted for INFO 450, VCU School of Business."
)
