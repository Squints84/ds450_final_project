"""Capital Bikeshare demand dashboard."""

import os
from pathlib import Path

from dash import Dash, Input, Output, State, ctx, dcc, html, no_update

from bike_data import DAY_TYPES, RIDER_GROUPS, data_view, read_hourly_csv, read_upload
from bike_heatmap import BikeHeatmap
from charts import WEEKDAYS, daily_scatter, hour_label, monthly_trend, weather_bars, weekday_heatmap

DATASET_URL = "https://doi.org/10.24432/C5W894"
REPO_URL = "https://github.com/Squints84/ds450_final_project"
SAMPLE_PATH = Path(__file__).parent / "data" / "hour.csv"
SAMPLE, _ = read_hourly_csv(SAMPLE_PATH)
SAMPLE_COLUMNS = SAMPLE.to_dict("list")
PLOT_CONFIG = {"displayModeBar": False, "responsive": True}

app = Dash(__name__, title="Capital Bikeshare Demand", update_title=None)
server = app.server
server.config["MAX_CONTENT_LENGTH"] = 15 * 1024 * 1024


def dataset_summary(hours, label, duplicates=0):
    dates = hours["dteday"]
    formatted = sorted({int(date[:4]) for date in dates})
    options = [{"label": "All years", "value": "all"}]
    options.extend({"label": str(year), "value": str(year)} for year in formatted)
    date_range = f"{dates.min()} to {dates.max()}"
    summary = f"{label} · {len(hours):,} hourly records · {date_range}"
    if duplicates:
        summary += f" · {duplicates:,} duplicate records removed"
    return summary, options


def dropdown(label, component_id, options, value):
    return html.Div(
        className="filter",
        children=[
            html.Label(label, htmlFor=component_id),
            dcc.Dropdown(id=component_id, options=options, value=value, clearable=False),
        ],
    )


def graph(component_id):
    return dcc.Graph(id=component_id, className="plot", config=PLOT_CONFIG)


def card(key, label, description, chart, controls=None):
    return html.Section(
        id=f"{key}-card",
        className="card",
        **{"aria-labelledby": f"{key}-title"},
        children=[
            html.Div(className="card-head", children=[
                html.P(label, className="card-label"),
                html.H2(id=f"{key}-title"),
                description,
            ]),
            chart,
            controls,
        ],
    )


initial_status, year_options = dataset_summary(SAMPLE, "UCI sample")
app.layout = html.Div(
    children=[
        dcc.Store(id="dataset", data=SAMPLE_COLUMNS),
        dcc.Download(id="sample-download"),
        html.Header(
            className="masthead",
            children=html.Div(className="frame", children=[
                html.H1("Capital Bikeshare Demand"),
                html.P("Explore when rentals are busiest and how demand varies with weather."),
            ]),
        ),
        html.Main(className="frame", children=[
            html.Section(className="filter-panel", **{"aria-label": "Data and filters"}, children=[
                html.Div(className="data-row", children=[
                    html.Div([
                        html.H2("Hourly rental data", className="data-title"),
                        html.Div(initial_status, id="dataset-status", role="status"),
                    ]),
                    html.Div(className="data-actions", children=[
                        dcc.Upload(
                            id="upload-csv",
                            children=html.Button("Upload hourly CSV", type="button", className="button primary"),
                            accept=".csv",
                            multiple=False,
                        ),
                        html.Button("Load sample", id="load-sample", type="button", className="button secondary"),
                        html.Button("Download sample", id="download-sample", type="button", className="button text"),
                    ]),
                ]),
                html.Div(id="upload-error", role="alert"),
                html.Div(className="filters", children=[
                    dropdown("Year", "year", year_options, "all"),
                    dropdown("Day type", "day-type", [
                        {"label": label, "value": key} for key, label in DAY_TYPES.items()
                    ], "all"),
                    dropdown("Rider group", "rider-group", [
                        {"label": label, "value": key} for key, label in RIDER_GROUPS.items()
                    ], "cnt"),
                ]),
            ]),
            html.Div(className="chart-grid", children=[
                card("trend", "Monthly trend", html.P("Average of the recorded hours in each calendar month."), graph("trend")),
                card("timing", "Weekday and hour", html.P("Average rentals per recorded hour in each time slot."), BikeHeatmap(id="heatmap", cells=[])),
                card(
                    "weather",
                    "Weather comparison",
                    html.P(id="weather-scope"),
                    graph("weather"),
                    html.Button("Clear time slot", id="clear-slot", type="button", className="button secondary clear-button", disabled=True),
                ),
                card("temperature", "Temperature and daily rentals", html.P(id="scatter-scope"), graph("temperature")),
            ]),
        ]),
        html.Footer(className="frame footer", children=[
            html.A("UCI Bike Sharing data", href=DATASET_URL, target="_blank", rel="noopener"),
            html.A("CC BY 4.0", href="https://creativecommons.org/licenses/by/4.0/", target="_blank", rel="noopener"),
            html.A("GitHub repository", href=REPO_URL, target="_blank", rel="noopener"),
        ]),
    ],
)


@app.callback(
    Output("dataset", "data"),
    Output("dataset-status", "children"),
    Output("year", "options"),
    Output("year", "value"),
    Output("upload-error", "children"),
    Input("upload-csv", "contents"),
    Input("load-sample", "n_clicks"),
    State("upload-csv", "filename"),
    prevent_initial_call=True,
)
def select_dataset(contents, _sample_click, filename):
    if ctx.triggered_id == "load-sample":
        return SAMPLE_COLUMNS, initial_status, year_options, "all", ""
    if not contents:
        return no_update, no_update, no_update, no_update, ""
    try:
        hours, duplicates = read_upload(contents)
    except ValueError as error:
        return no_update, no_update, no_update, no_update, str(error)
    status, options = dataset_summary(hours, filename or "Uploaded CSV", duplicates)
    return hours.to_dict("list"), status, options, "all", ""


@app.callback(
    Output("sample-download", "data"),
    Input("download-sample", "n_clicks"),
    prevent_initial_call=True,
)
def download_sample(_clicks):
    return dcc.send_file(SAMPLE_PATH)


@app.callback(
    Output("heatmap", "selection"),
    Input("clear-slot", "n_clicks"),
    Input("dataset", "data"),
    prevent_initial_call=True,
)
def clear_slot(_clicks, _data):
    return None


@app.callback(
    Output("trend", "figure"),
    Output("trend-title", "children"),
    Output("heatmap", "cells"),
    Output("timing-title", "children"),
    Output("temperature", "figure"),
    Output("temperature-title", "children"),
    Output("scatter-scope", "children"),
    Input("dataset", "data"),
    Input("year", "value"),
    Input("day-type", "value"),
    Input("rider-group", "value"),
)
def update_main_charts(data, year, day_type, metric):
    hours = data_view(data, year, day_type)
    trend, trend_title = monthly_trend(hours, metric)
    cells, timing_title = weekday_heatmap(hours, metric)
    scatter, scatter_title, count = daily_scatter(hours, metric)
    scope = f"{count:,} complete days with 24 recorded hours. Each point is one day."
    return trend, trend_title, cells, timing_title, scatter, scatter_title, scope


@app.callback(
    Output("weather", "figure"),
    Output("weather-title", "children"),
    Output("weather-scope", "children"),
    Output("clear-slot", "disabled"),
    Input("dataset", "data"),
    Input("year", "value"),
    Input("day-type", "value"),
    Input("rider-group", "value"),
    Input("heatmap", "selection"),
)
def update_weather(data, year, day_type, metric, selection):
    hours = data_view(data, year, day_type)
    scope = "All time slots matching the filters"
    if selection:
        weekday, hour = selection["weekday"], selection["hour"]
        hours = hours.loc[hours["weekday"].eq(weekday) & hours["hr"].eq(hour)]
        scope = f"{WEEKDAYS[weekday]} at {hour_label(hour)}"
    fig, title = weather_bars(hours, metric)
    sample = f"{len(hours):,} recorded hours"
    return fig, title, f"{scope} · {sample}. Hover for category counts.", not selection


@server.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 8050)), debug=False)
