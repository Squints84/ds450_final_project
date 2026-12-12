"""Validate an hourly bike-sharing CSV and prepare it for the dashboard."""

import base64
import binascii
import io

import pandas as pd

UPLOAD_LIMIT = 5 * 1024 * 1024
COUNT_COLUMNS = ["cnt", "casual", "registered"]
REQUIRED_COLUMNS = ["dteday", "hr", "workingday", "weathersit", "temp", *COUNT_COLUMNS]
RIDER_GROUPS = {"cnt": "All riders", "casual": "Casual riders", "registered": "Registered riders"}
DAY_TYPES = {"all": "All days", "work": "Working days", "off": "Weekends and holidays"}
WEATHER = {1: "Clear / partly cloudy", 2: "Mist / cloudy", 3: "Light rain / snow", 4: "Severe weather"}


def read_hourly_csv(source):
    """Read the fields used by the plots and return data plus a duplicate count."""
    try:
        raw = pd.read_csv(source, encoding="utf-8-sig", low_memory=False)
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as error:
        raise ValueError("Choose a readable, comma-separated UTF-8 CSV.") from error

    raw = raw.dropna(how="all")
    raw.columns = raw.columns.str.strip().str.lower()
    missing = [column for column in REQUIRED_COLUMNS if column not in raw]
    if missing:
        raise ValueError(f"Missing columns: {', '.join(missing)}. Use the hourly CSV format.")
    if not raw.columns.is_unique:
        raise ValueError("Each CSV column needs a unique name.")
    if raw.empty:
        raise ValueError("The file has no hourly records.")

    hours = raw[REQUIRED_COLUMNS].copy()
    date = pd.to_datetime(hours["dteday"], format="%Y-%m-%d", errors="coerce")
    if date.isna().any():
        raise ValueError("Every dteday value needs a valid date in YYYY-MM-DD format.")
    hours["dteday"] = date.dt.strftime("%Y-%m-%d")

    integer_ranges = {
        "hr": (0, 23),
        "workingday": (0, 1),
        "weathersit": (1, 4),
        **dict.fromkeys(COUNT_COLUMNS, (0, 2**31 - 1)),
    }
    for column, (low, high) in integer_ranges.items():
        values = pd.to_numeric(hours[column], errors="coerce")
        if not (values.between(low, high) & values.mod(1).eq(0)).all():
            raise ValueError(f"{column} must contain whole numbers between {low:,} and {high:,}.")
        hours[column] = values.astype("int64")

    hours["temp"] = pd.to_numeric(hours["temp"], errors="coerce")
    if not hours["temp"].between(0, 1).all():
        raise ValueError("temp must contain normalized hourly temperatures between 0 and 1.")
    if not hours["cnt"].eq(hours["casual"] + hours["registered"]).all():
        raise ValueError("cnt must equal casual plus registered in every row.")

    before = len(hours)
    hours = hours.drop_duplicates()
    if hours.duplicated(["dteday", "hr"]).any():
        raise ValueError("Conflicting rows share a date and hour. Keep one record per hour.")
    if hours.groupby("dteday")["workingday"].nunique().gt(1).any():
        raise ValueError("workingday must be consistent across the hours of each date.")
    return hours.sort_values(["dteday", "hr"], ignore_index=True), before - len(hours)


def read_upload(contents):
    try:
        payload = contents.split(",", 1)[1]
        if len(payload) > 4 * ((UPLOAD_LIMIT + 2) // 3):
            raise ValueError("Choose a CSV of 5 MB or less.")
        decoded = base64.b64decode(payload, validate=True)
    except (IndexError, binascii.Error) as error:
        raise ValueError("The upload could not be read. Choose the CSV again.") from error
    if len(decoded) > UPLOAD_LIMIT:
        raise ValueError("Choose a CSV of 5 MB or less.")
    return read_hourly_csv(io.BytesIO(decoded))


def data_view(columns, year, day_type):
    hours = pd.DataFrame(columns, columns=REQUIRED_COLUMNS)
    hours["date"] = pd.to_datetime(hours["dteday"], format="%Y-%m-%d")
    hours["weekday"] = hours["date"].dt.dayofweek
    if year != "all":
        hours = hours.loc[hours["date"].dt.year.eq(int(year))]
    if day_type != "all":
        hours = hours.loc[hours["workingday"].eq(int(day_type == "work"))]
    return hours
