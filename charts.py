"""Aggregate hourly observations and build the dashboard's chart views."""

import pandas as pd
import plotly.graph_objects as go

from bike_data import WEATHER

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
INK = "#173830"
MUTED = "#4e635d"
TEAL = "#087969"
DARK_TEAL = "#005749"
GRID = "#e3ebe7"


def hour_label(hour):
    return f"{hour % 12 or 12} {'AM' if hour < 12 else 'PM'}"


def figure(**margins):
    fig = go.Figure()
    fig.update_layout(
        template="plotly_white",
        font={"family": "system-ui, sans-serif", "size": 12, "color": MUTED},
        margin={**{"l": 56, "r": 19, "t": 12, "b": 49}, **margins},
        showlegend=False,
        hoverlabel={"bgcolor": "#f8fffb", "font_color": INK},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#ffffff",
    )
    fig.update_xaxes(gridcolor=GRID, fixedrange=True, zeroline=False)
    fig.update_yaxes(gridcolor=GRID, fixedrange=True, zeroline=False)
    return fig


def empty_figure(message):
    fig = figure(l=10, r=10, t=16, b=16)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.add_annotation(text=message, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False)
    return fig


def monthly_trend(hours, metric):
    if hours.empty:
        return empty_figure("No hours match these filters."), "No monthly observations"
    summary = hours.groupby(hours["date"].dt.to_period("M"))[metric].agg(["mean", "size"])
    peak = summary["mean"].max()
    leaders = summary.index[summary["mean"].eq(peak)]
    if len(leaders) > 1:
        title = f"{len(leaders)} months tied at {peak:,.1f} rentals per hour"
    else:
        verb = "averaged" if len(summary) == 1 else "led at"
        title = f"{leaders[0].strftime('%B %Y')} {verb} {peak:,.1f} rentals per hour"

    # Explicit nulls break the line wherever the CSV has no observations for a month.
    summary = summary.reindex(pd.period_range(summary.index.min(), summary.index.max(), freq="M"))
    fig = figure()
    fig.add_scatter(
        x=summary.index.to_timestamp().strftime("%Y-%m-%d").tolist(),
        y=[None if pd.isna(value) else value for value in summary["mean"]],
        customdata=summary["size"].fillna(0).astype(int).tolist(),
        mode="lines+markers",
        line={"color": TEAL, "width": 2.6},
        marker={"size": [9 if month in leaders else 6 for month in summary.index], "color": TEAL},
        hovertemplate="%{x|%B %Y}<br>%{y:,.1f} rentals / hour<br>%{customdata:,} recorded hours<extra></extra>",
    )
    dates = summary.index.to_timestamp()
    padding = pd.Timedelta(days=12)
    fig.update_xaxes(
        type="date", range=[dates.min() - padding, dates.max() + padding],
        dtick="M3" if len(summary) > 8 else "M1", tickformat="%b\n%Y", showgrid=False,
    )
    fig.update_yaxes(title="Rentals per hour", rangemode="tozero", nticks=5)
    return fig, title


def weekday_heatmap(hours, metric):
    if hours.empty:
        return [], "No hourly observations"
    summary = hours.groupby(["weekday", "hr"], as_index=False).agg(
        mean=(metric, "mean"), count=(metric, "size")
    )
    peak = summary["mean"].max()
    leaders = summary.loc[summary["mean"].eq(peak)]
    if len(leaders) > 1:
        title = f"{len(leaders)} time slots tied at {peak:,.1f} rentals per hour"
    else:
        weekday, hour = leaders.iloc[0][["weekday", "hr"]].astype(int)
        verb = "averaged" if len(summary) == 1 else "led at"
        title = f"{WEEKDAYS[weekday]} at {hour_label(hour)} {verb} {peak:,.1f} rentals per hour"
    return summary.to_dict("records"), title


def weather_bars(hours, metric):
    if hours.empty:
        return empty_figure("No hours match this selection."), "No weather observations"
    summary = hours.groupby("weathersit")[metric].agg(["mean", "size"])
    labels = [WEATHER[code] for code in summary.index]
    peak = summary["mean"].max()
    leaders = summary.index[summary["mean"].eq(peak)]
    if len(leaders) > 1:
        title = f"{len(leaders)} weather categories tied at {peak:,.1f} rentals per hour"
    else:
        verb = "averaged" if len(summary) == 1 else "led at"
        title = f"{WEATHER[leaders[0]]} {verb} {peak:,.1f} rentals per hour"

    fig = figure(l=130, r=43)
    fig.add_bar(
        x=summary["mean"].tolist(),
        y=labels,
        orientation="h",
        customdata=summary["size"].tolist(),
        text=[f"{average:,.1f}" for average in summary["mean"]],
        textposition="outside",
        textfont={"size": 11, "color": INK},
        cliponaxis=False,
        marker={"color": [DARK_TEAL if code in leaders else "#83bbad" for code in summary.index]},
        hovertemplate="%{y}<br>%{x:,.1f} rentals / hour<br>%{customdata:,} recorded hours<extra></extra>",
    )
    fig.update_xaxes(title="Rentals per hour", range=[0, max(1, peak * 1.13)], nticks=5)
    fig.update_yaxes(categoryorder="array", categoryarray=labels[::-1], showgrid=False, tickfont={"size": 11})
    return fig, title


def daily_scatter(hours, metric):
    days = hours.assign(temp_c=hours["temp"] * 47 - 8).groupby("date").agg(
        rentals=(metric, "sum"), temp_c=("temp_c", "mean"), hours=("hr", "size")
    )
    days = days.loc[days["hours"].eq(24)]
    if days.empty:
        return empty_figure("The scatter needs a day with 24 recorded hours."), "No complete days", 0

    has_variation = days[["temp_c", "rentals"]].nunique().gt(1).all()
    association = days["temp_c"].corr(days["rentals"]) if has_variation else float("nan")
    if pd.isna(association):
        title = "Daily totals and temperatures for the available days"
    elif association >= 0.25:
        title = "Warmer days tended to have more rentals"
    elif association <= -0.25:
        title = "Warmer days tended to have fewer rentals"
    else:
        title = "Daily rentals showed little linear association with temperature"

    fig = figure()
    fig.add_scatter(
        x=days["temp_c"].tolist(),
        y=days["rentals"].tolist(),
        customdata=days.index.strftime("%b %d, %Y").tolist(),
        mode="markers",
        marker={"size": 7, "color": "rgba(8, 121, 105, 0.52)", "line": {"width": 0}},
        hovertemplate="%{customdata}<br>Mean temperature %{x:.1f} °C<br>%{y:,} daily rentals<extra></extra>",
    )
    fig.update_xaxes(title="Mean daily temperature (°C)", nticks=7)
    fig.update_yaxes(title="Daily rentals", rangemode="tozero", nticks=5)
    return fig, title, len(days)
