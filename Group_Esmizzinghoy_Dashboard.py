    """
    Group Esmizzinghoy | Global Superstore Business Analytics Dashboard
    Run:
        pip install pandas plotly dash
        python Group_Esmizzinghoy_Dashboard.py
    Then open the local URL printed in the terminal.
    Keep Group_Esmizzinghoy_Dataset.csv in the same folder.
    """
    from pathlib import Path
    import pandas as pd
    import numpy as np
    import plotly.express as px
    from dash import Dash, dcc, html, Input, Output

    DATA_FILE = Path(__file__).with_name("Group_Esmizzinghoy_Dataset.csv")
    raw = pd.read_csv(DATA_FILE, encoding="latin1")
    df = raw.drop(columns=["ji_lu-shu", "Order Date", "Ship Date"]).copy()
    start = pd.to_datetime(df["Year"].astype(str) + "-01-01")
    df["Approx_Date"] = start + pd.to_timedelta((df["weeknum"] - 1) * 7 + 3, unit="D")
    year_end = pd.to_datetime(df["Year"].astype(str) + "-12-31")
    df["Approx_Date"] = df["Approx_Date"].where(df["Approx_Date"] <= year_end, year_end)
    df["Month"] = df["Approx_Date"].dt.to_period("M").dt.to_timestamp()
    df["Profit_Margin"] = np.where(df["Sales"] > 0, df["Profit"] / df["Sales"], np.nan)
    df["Discount_Band"] = pd.cut(
        df["Discount"], [-0.001, 0, .10, .20, .30, .40, .50, 1.0],
        labels=["0%", "0-10%", "10-20%", "20-30%", "30-40%", "40-50%", "50%+"]
    )

    app = Dash(__name__)
    app.title = "Global Superstore | Business Analytics"
    markets = sorted(df["Market"].dropna().unique())
    years = sorted(df["Year"].dropna().unique())
    categories = sorted(df["Category"].dropna().unique())

    app.layout = html.Div([
        html.Div([
            html.H1("Global Superstore | Executive Performance Dashboard"),
            html.P("Sales, profitability, discount exposure and shipping cost across global markets (2011–2014)."),
            html.P("Data note: monthly trends use reconstructed approximate dates because the supplied Order Date and Ship Date fields are corrupted.",
                className="note")
        ], className="header"),
        html.Div([
            html.Div([html.Label("Market"), dcc.Dropdown(
                id="market", options=[{"label": x, "value": x} for x in markets],
                value=markets, multi=True, placeholder="Select markets")]),
            html.Div([html.Label("Year"), dcc.Dropdown(
                id="year", options=[{"label": str(x), "value": int(x)} for x in years],
                value=years, multi=True, placeholder="Select years")]),
            html.Div([html.Label("Category"), dcc.Dropdown(
                id="category", options=[{"label": x, "value": x} for x in categories],
                value=categories, multi=True, placeholder="Select categories")])
        ], className="filters"),
        html.Div(id="kpis", className="kpis"),
        html.Div([
            dcc.Graph(id="trend"),
            dcc.Graph(id="profit-heatmap"),
            dcc.Graph(id="treemap"),
            dcc.Graph(id="discount-margin"),
            dcc.Graph(id="ship-cost")
        ], className="charts"),
        html.Footer("Source: Enhanced Superstore Sales Dataset (Global Superstore), Kaggle. Analysis is descriptive; no Returns or People lookup tables were included in the supplied CSV.")
    ], className="page")

    @app.callback(
        Output("kpis", "children"),
        Output("trend", "figure"),
        Output("profit-heatmap", "figure"),
        Output("treemap", "figure"),
        Output("discount-margin", "figure"),
        Output("ship-cost", "figure"),
        Input("market", "value"), Input("year", "value"), Input("category", "value")
    )
    def update_dashboard(selected_markets, selected_years, selected_categories):
        d = df[
            df["Market"].isin(selected_markets or []) &
            df["Year"].isin(selected_years or []) &
            df["Category"].isin(selected_categories or [])
        ].copy()

        sales, profit = d["Sales"].sum(), d["Profit"].sum()
        margin = profit / sales * 100 if sales else 0
        kpis = [
            html.Div([html.Span("Sales"), html.Strong(f"${sales:,.0f}")], className="kpi"),
            html.Div([html.Span("Profit"), html.Strong(f"${profit:,.0f}")], className="kpi"),
            html.Div([html.Span("Profit margin"), html.Strong(f"{margin:.1f}%")], className="kpi"),
            html.Div([html.Span("Order lines"), html.Strong(f"{len(d):,}")], className="kpi")
        ]

        monthly = d.groupby("Month", as_index=False)[["Sales", "Profit"]].sum().melt(
            id_vars="Month", var_name="Metric", value_name="USD")
        trend = px.line(monthly, x="Month", y="USD", color="Metric", markers=True,
                        title="Monthly Sales and Profit (approximate dates)")
        trend.update_layout(xaxis_title="Approximate month", yaxis_title="USD")

        pivot = d.pivot_table(index="Sub-Category", columns="Market", values="Profit", aggfunc="sum")
        heat = px.imshow(pivot, color_continuous_midpoint=0, color_continuous_scale="RdYlGn",
                        aspect="auto", title="Total Profit | Sub-Category × Market",
                        labels={"x":"Market", "y":"Sub-Category", "color":"Profit (USD)"})
        tree_data = d.groupby(["Market", "Region", "Country", "Category"], as_index=False)["Sales"].sum()
        tree = px.treemap(tree_data, path=["Market", "Region", "Country", "Category"], values="Sales",
                        title="Revenue Drill-Down | Market → Region → Country → Category")
        bands = d.groupby("Discount_Band", observed=True, as_index=False).agg(
            Sales=("Sales","sum"), Profit=("Profit","sum"))
        bands["Profit Margin (%)"] = np.where(bands["Sales"] > 0, bands["Profit"] / bands["Sales"] * 100, 0)
        disc = px.bar(bands, x="Discount_Band", y="Profit Margin (%)", title="Profit Margin by Discount Band",
                    labels={"Discount_Band":"Discount band"})
        disc.add_hline(y=0, line_dash="dash", line_color="red")

        ship = d.groupby("Ship Mode", as_index=False).agg(Sales=("Sales","sum"), Shipping=("Shipping Cost","sum"))
        ship["Shipping Cost (% of Sales)"] = np.where(ship["Sales"] > 0, ship["Shipping"] / ship["Sales"] * 100, 0)
        shipfig = px.bar(ship, x="Ship Mode", y="Shipping Cost (% of Sales)",
                        title="Shipping Cost as a Share of Sales by Ship Mode",
                        labels={"Ship Mode":"Ship mode"})
        return kpis, trend, heat, tree, disc, shipfig

    if __name__ == "__main__":
        app.run(debug=True)
