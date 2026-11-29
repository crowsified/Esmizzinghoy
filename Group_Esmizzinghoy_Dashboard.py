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