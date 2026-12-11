from dash import Dash, Input, Output, callback, dcc, html
import plotly.express as px

# Load sample dataset
df = px.data.gapminder()
continents = ["All"] + sorted(df["continent"].unique().tolist())

METRICS = {
    "lifeExp": "Life Expectancy (years)",
    "gdpPercap": "GDP per Capita (USD)",
    "pop": "Population",
}

app = Dash(__name__, title="DS450 Starter Dash App")
server = app.server

app.layout = html.Div(
    className="container",
    children=[
        html.Header(
            className="header",
            children=[
                html.H1("DS450 Starter Dash App"),
                html.P(
                    "Interactive starter template built with Plotly Dash. "
                    "Filter by continent and metric to explore trends over time."
                ),
            ],
        ),
        html.Div(
            className="controls",
            children=[
                html.Div(
                    className="control-group",
                    children=[
                        html.Label("Continent", htmlFor="continent-dropdown"),
                        dcc.Dropdown(
                            id="continent-dropdown",
                            options=[{"label": c, "value": c} for c in continents],
                            value="All",
                            clearable=False,
                        ),
                    ],
                ),
                html.Div(
                    className="control-group",
                    children=[
                        html.Label("Metric", htmlFor="metric-dropdown"),
                        dcc.Dropdown(
                            id="metric-dropdown",
                            options=[
                                {"label": label, "value": key}
                                for key, label in METRICS.items()
                            ],
                            value="lifeExp",
                            clearable=False,
                        ),
                    ],
                ),
            ],
        ),
        html.Div(
            className="card",
            children=[dcc.Graph(id="trend-graph")],
        ),
    ],
)


@callback(
    Output("trend-graph", "figure"),
    Input("continent-dropdown", "value"),
    Input("metric-dropdown", "value"),
)
def update_graph(selected_continent: str, selected_metric: str):
    filtered = (
        df if selected_continent == "All" else df[df["continent"] == selected_continent]
    )
    grouped = (
        filtered.groupby(["year", "continent"], as_index=False)[selected_metric]
        .mean()
    )

    metric_label = METRICS[selected_metric]
    title_scope = (
        "All Continents" if selected_continent == "All" else selected_continent
    )

    fig = px.line(
        grouped,
        x="year",
        y=selected_metric,
        color="continent",
        markers=True,
        title=f"Average {metric_label} Over Time ({title_scope})",
        labels={
            "year": "Year",
            selected_metric: metric_label,
            "continent": "Continent",
        },
        template="plotly_white",
    )
    fig.update_layout(margin={"l": 40, "r": 20, "t": 60, "b": 40})
    return fig


if __name__ == "__main__":
    app.run(debug=True)
