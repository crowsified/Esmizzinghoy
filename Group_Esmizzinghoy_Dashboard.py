"""
GROUP ESMIZZINGHOY | GLOBAL SUPERSTORE BUSINESS ANALYTICS DASHBOARD

Requirements:
    python -m pip install pandas numpy plotly dash

Run:
    python Group_Esmizzinghoy_Dashboard.py

IMPORTANT:
    Keep Group_Esmizzinghoy_Dataset.csv in the same folder as this file.
    Then open the local address shown in the terminal (usually http://127.0.0.1:8050/).
"""

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
from dash import Dash, Input, Output, dcc, html


# --------------------------------------------------
# 1. LOAD AND PREPARE THE DATASET
# --------------------------------------------------

DATA_FILE = Path(__file__).with_name("Group_Esmizzinghoy_Dataset.csv")

if not DATA_FILE.exists():
    raise FileNotFoundError(
        f"Dataset not found: {DATA_FILE}\n"
        "Place Group_Esmizzinghoy_Dataset.csv in the same folder as this Python file."
    )

raw = pd.read_csv(DATA_FILE, encoding="latin1")

required_columns = [
    "Market", "Year", "Category", "Sales", "Profit", "Discount",
    "Shipping Cost", "Ship Mode", "Sub-Category", "Region", "Country", "weeknum"
]
missing_columns = [column for column in required_columns if column not in raw.columns]

if missing_columns:
    raise ValueError("The dataset is missing these required columns: " + ", ".join(missing_columns))

# The original Order Date and Ship Date columns are corrupted in the supplied file.
# They are not used to calculate exact dates or fulfillment lead time.
df = raw.drop(columns=["ji_lu-shu", "Order Date", "Ship Date"], errors="ignore").copy()

# Convert numeric fields to numeric values in case they were read as text.
for column in ["Year", "weeknum", "Sales", "Profit", "Discount", "Shipping Cost", "Quantity"]:
    if column in df.columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

# Reconstruct an approximate date using Year and weeknum.
# This is only an approximation and must not be treated as the original order date.
week_start = pd.to_datetime(df["Year"].astype("Int64").astype(str) + "-01-01", errors="coerce")
df["Approx_Date"] = week_start + pd.to_timedelta((df["weeknum"] - 1) * 7 + 3, unit="D")

year_end = pd.to_datetime(df["Year"].astype("Int64").astype(str) + "-12-31", errors="coerce")
df["Approx_Date"] = df["Approx_Date"].where(
    df["Approx_Date"].isna() | year_end.isna() | (df["Approx_Date"] <= year_end),
    year_end
)
df["Month"] = df["Approx_Date"].dt.to_period("M").dt.to_timestamp()

# Calculate profit margin only when Sales is greater than zero.
df["Profit_Margin"] = np.where(
    df["Sales"] > 0,
    (df["Profit"] / df["Sales"]) * 100,
    np.nan
)

# Group discounts into readable ranges.
df["Discount_Band"] = pd.cut(
    df["Discount"],
    bins=[-0.001, 0, 0.10, 0.20, 0.30, 0.40, 0.50, 1.0],
    labels=["0%", "0-10%", "10-20%", "20-30%", "30-40%", "40-50%", "50%+"],
    include_lowest=True
)


# --------------------------------------------------
# 2. DASHBOARD SETUP
# --------------------------------------------------

app = Dash(__name__)
app.title = "Global Superstore | Business Analytics"

markets = sorted(df["Market"].dropna().unique().tolist())
years = sorted(df["Year"].dropna().astype(int).unique().tolist())
categories = sorted(df["Category"].dropna().unique().tolist())

app.layout = html.Div(
    [
        html.Div(
            [
                html.H1("Global Superstore | Executive Performance Dashboard"),
                html.P(
                    "Sales, profitability, discount exposure, and shipping cost "
                    "across global markets (2011–2014)."
                ),
                html.P(
                    "Data note: Monthly trends use reconstructed approximate dates "
                    "because the supplied Order Date and Ship Date fields are corrupted.",
                    className="note",
                ),
            ],
            className="header",
        ),

        html.Div(
            [
                html.Div(
                    [
                        html.Label("Market"),
                        dcc.Dropdown(
                            id="market",
                            options=[{"label": market, "value": market} for market in markets],
                            value=markets,
                            multi=True,
                            placeholder="Select markets",
                        ),
                    ]
                ),
                html.Div(
                    [
                        html.Label("Year"),
                        dcc.Dropdown(
                            id="year",
                            options=[{"label": str(year), "value": year} for year in years],
                            value=years,
                            multi=True,
                            placeholder="Select years",
                        ),
                    ]
                ),
                html.Div(
                    [
                        html.Label("Category"),
                        dcc.Dropdown(
                            id="category",
                            options=[{"label": category, "value": category} for category in categories],
                            value=categories,
                            multi=True,
                            placeholder="Select categories",
                        ),
                    ]
                ),
            ],
            className="filters",
        ),

        html.Div(id="kpis", className="kpis"),

        html.Div(
            [
                dcc.Graph(id="trend"),
                dcc.Graph(id="profit-heatmap"),
                dcc.Graph(id="treemap"),
                dcc.Graph(id="discount-margin"),
                dcc.Graph(id="ship-cost"),
            ],
            className="charts",
        ),

        html.Footer(
            "Source: Enhanced Superstore Sales Dataset (Global Superstore), Kaggle. "
            "The supplied CSV does not include Returns or People lookup tables. "
            "Monthly dates are approximate."
        ),
    ],
    className="page",
)


# --------------------------------------------------
# 3. UPDATE DASHBOARD BASED ON FILTERS
# --------------------------------------------------

@app.callback(
    Output("kpis", "children"),
    Output("trend", "figure"),
    Output("profit-heatmap", "figure"),
    Output("treemap", "figure"),
    Output("discount-margin", "figure"),
    Output("ship-cost", "figure"),
    Input("market", "value"),
    Input("year", "value"),
    Input("category", "value"),
)
def update_dashboard(selected_markets, selected_years, selected_categories):
    # Apply all three filters. Empty selections return an empty dataset.
    d = df[
        (df["Market"].isin(selected_markets or []))
        & (df["Year"].isin(selected_years or []))
        & (df["Category"].isin(selected_categories or []))
    ].copy()

    # Empty-state figures prevent errors when no filter values are selected.
    if d.empty:
        empty_figures = []
        for title in [
            "Monthly Sales and Profit (approximate dates)",
            "Total Profit | Sub-Category × Market",
            "Revenue Drill-Down | Market → Region → Country → Category",
            "Profit Margin by Discount Band",
            "Shipping Cost as a Share of Sales by Ship Mode",
        ]:
            fig = px.scatter(title=title)
            fig.update_layout(
                xaxis={"visible": False},
                yaxis={"visible": False},
                annotations=[{
                    "text": "No data available. Select at least one value in each filter.",
                    "xref": "paper",
                    "yref": "paper",
                    "x": 0.5,
                    "y": 0.5,
                    "showarrow": False,
                }],
            )
            empty_figures.append(fig)

        empty_kpis = [
            html.Div([html.Span("Sales"), html.Strong("$0")], className="kpi"),
            html.Div([html.Span("Profit"), html.Strong("$0")], className="kpi"),
            html.Div([html.Span("Profit margin"), html.Strong("0.0%")], className="kpi"),
            html.Div([html.Span("Order lines"), html.Strong("0")], className="kpi"),
        ]
        return empty_kpis, *empty_figures

    # KPI calculations.
    total_sales = d["Sales"].sum()
    total_profit = d["Profit"].sum()
    profit_margin = (total_profit / total_sales * 100) if total_sales else 0
    order_lines = len(d)

    kpis = [
        html.Div(
            [html.Span("Sales"), html.Strong(f"${total_sales:,.0f}")],
            className="kpi",
        ),
        html.Div(
            [html.Span("Profit"), html.Strong(f"${total_profit:,.0f}")],
            className="kpi",
        ),
        html.Div(
            [html.Span("Profit margin"), html.Strong(f"{profit_margin:.1f}%")],
            className="kpi",
        ),
        html.Div(
            [html.Span("Order lines"), html.Strong(f"{order_lines:,}")],
            className="kpi",
        ),
    ]

    # Chart 1: Approximate monthly sales and profit trend.
    monthly = (
        d.dropna(subset=["Month"])
        .groupby("Month", as_index=False)[["Sales", "Profit"]]
        .sum()
        .melt(id_vars="Month", var_name="Metric", value_name="USD")
    )
    trend = px.line(
        monthly,
        x="Month",
        y="USD",
        color="Metric",
        markers=True,
        title="Monthly Sales and Profit (approximate dates)",
    )
    trend.update_layout(xaxis_title="Approximate month", yaxis_title="USD")

    # Chart 2: Profit by sub-category and market.
    pivot = d.pivot_table(
        index="Sub-Category",
        columns="Market",
        values="Profit",
        aggfunc="sum",
        observed=False,
    )
    heat = px.imshow(
        pivot,
        color_continuous_midpoint=0,
        color_continuous_scale="RdYlGn",
        aspect="auto",
        title="Total Profit | Sub-Category × Market",
        labels={"x": "Market", "y": "Sub-Category", "color": "Profit (USD)"},
    )

    # Chart 3: Revenue hierarchy.
    tree_data = (
        d.groupby(["Market", "Region", "Country", "Category"], as_index=False)["Sales"]
        .sum()
    )
    tree = px.treemap(
        tree_data,
        path=["Market", "Region", "Country", "Category"],
        values="Sales",
        title="Revenue Drill-Down | Market → Region → Country → Category",
    )

    # Chart 4: Profit margin by discount band.
    bands = (
        d.groupby("Discount_Band", observed=True, as_index=False)
        .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
    )
    bands["Profit Margin (%)"] = np.where(
        bands["Sales"] > 0,
        bands["Profit"] / bands["Sales"] * 100,
        0,
    )
    discount_fig = px.bar(
        bands,
        x="Discount_Band",
        y="Profit Margin (%)",
        title="Profit Margin by Discount Band",
        labels={"Discount_Band": "Discount band"},
    )
    discount_fig.add_hline(y=0, line_dash="dash", line_color="red")

    # Chart 5: Shipping cost as a percentage of sales by ship mode.
    ship = (
        d.groupby("Ship Mode", as_index=False)
        .agg(Sales=("Sales", "sum"), Shipping=("Shipping Cost", "sum"))
    )
    ship["Shipping Cost (% of Sales)"] = np.where(
        ship["Sales"] > 0,
        ship["Shipping"] / ship["Sales"] * 100,
        0,
    )
    ship_fig = px.bar(
        ship,
        x="Ship Mode",
        y="Shipping Cost (% of Sales)",
        title="Shipping Cost as a Share of Sales by Ship Mode",
        labels={"Ship Mode": "Ship mode"},
    )

    return kpis, trend, heat, tree, discount_fig, ship_fig


# --------------------------------------------------
# 4. RUN THE DASHBOARD
# --------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)