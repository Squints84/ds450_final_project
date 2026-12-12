# Capital Bikeshare Demand

A Dash dashboard for a Capital Bikeshare operations planner deciding when to schedule systemwide coverage and bike redistribution. It explores how rental counts vary by month, day and hour, weather, and temperature.

## Run locally

Use Python 3.12. Create a virtual environment in the repository and activate it.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

In PowerShell, activate the environment with `.\.venv\Scripts\Activate.ps1` after creating it. Open [http://127.0.0.1:8050](http://127.0.0.1:8050).

## Explore the dashboard

- Use **Year**, **Day type**, or **Rider group** to update the four views. A working day excludes weekends and holidays.
- Select a weekday/hour cell to recalculate the weather bars for that slot. Select it again or click **Clear time slot** to restore the overall comparison. The heatmap supports Tab, arrow keys, and Enter.
- Hover on the line, bars, or scatter points to see exact values. The weather bars show the number of observed hours per category in the tooltip.
- Use **Upload hourly CSV** to replace the example. **Download sample** provides the original source CSV, and **Load sample** restores it. Uploads stay in memory for the open page and do not replace the bundled file.

## Dataset and upload schema

The bundled [hour.csv](data/hour.csv) contains 17,379 systemwide observed hours from Washington, D.C., for 2011–2012. It is part of [Bike Sharing](https://doi.org/10.24432/C5W894) by Hadi Fanaee-T, distributed by the UCI Machine Learning Repository under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The original [dataset documentation](data/Readme.txt) is included.

Uploads must be UTF-8 CSVs of at most 5 MB and follow the source's hourly schema. Extra columns are allowed.

| Required column | Value |
| --- | --- |
| `dteday` | Calendar date in YYYY-MM-DD format |
| `hr` | Local hour from 0 to 23 |
| `workingday` | 1 for a working day, 0 for weekends or holidays |
| `weathersit` | 1 clear/partly cloudy, 2 mist/cloudy, 3 light rain/snow, 4 severe weather |
| `temp` | Hourly temperature normalized to 0–1 by UCI |
| `cnt`, `casual`, `registered` | Nonnegative integer counts, with `cnt = casual + registered` |

The app removes repeated records with identical values in the required fields and rejects invalid fields or conflicting rows for the same date and hour. Monthly, weekday-hour, and weather averages use recorded hours. The scatter uses dates with all 24 hours present and converts the hourly temperature to Celsius before calculating the daily mean. The sample is historical and lacks station inventory or trip origin and destination information.

## Implementation

`app.py` wires the upload and filters to the chart callbacks. `bike_data.py` validates the CSV and derives timing attributes. `charts.py` computes aggregates for the Plotly line, bars, scatter, and the custom heatmap. `bike_heatmap/` contains the Dash Python wrapper and JavaScript/React component. It colors cells directly from the aggregates and sends a selected weekday and hour to Dash via `setProps`. It needs no separate Node build.

## Deploy on Render

1. Put the final app files on the GitHub branch you intend to deploy.
2. In [Render](https://dashboard.render.com/), choose **New Blueprint** and select this repository and branch. The included `render.yaml` configures a free Python web service with a `/health` check.
3. Alternatively, create a Python **Web Service** for the same repository and branch. Use `pip install -r requirements.txt` for the build command and `gunicorn app:server --bind 0.0.0.0:$PORT` for the start command. Set `PYTHON_VERSION` to `3.12.10` in Render.
4. Open the issued public URL in a fresh browser, allow for the initial cold start, and test a CSV upload and a heatmap selection. Put that exact URL in the report and slides and keep the service live through final grading.
