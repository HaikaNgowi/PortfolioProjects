"""Descriptive analysis of reported US accident records (not accident risk)."""
from pathlib import Path
import argparse
import calendar
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

FIELDS = ["City", "State", "Start_Time", "Start_Lat", "Start_Lng", "Weather_Condition"]
BURGUNDY = "#70233D"
GRAY = "#24262B"


def load_data(csv_path):
    return pd.read_csv(csv_path, usecols=FIELDS, low_memory=False)


def summarize(data):
    """Keep independent denominators for each analysis; do not drop all incomplete rows."""
    count = len(data)
    timestamps = pd.to_datetime(data["Start_Time"], errors="coerce", format="mixed")
    weather = data["Weather_Condition"].dropna()
    places = data.dropna(subset=["City", "State"]).copy()
    locations = pd.to_numeric(data["Start_Lat"], errors="coerce").between(-90, 90) & (
        pd.to_numeric(data["Start_Lng"], errors="coerce").between(-180, 180))
    summary = {
        "records": count,
        "valid_times": int(timestamps.notna().sum()),
        "known_city_and_state": len(places),
        "known_weather": len(weather),
        "valid_coordinates": int(locations.sum()),
        "earliest_timestamp": str(timestamps.min()),
        "latest_timestamp": str(timestamps.max()),
    }
    missing = data[FIELDS].isna().mean().mul(100).sort_values()
    city_counts = (places["City"].str.cat(places["State"], sep=", ")
                   .value_counts())
    hourly = timestamps.dt.hour.value_counts().reindex(range(24), fill_value=0).sort_index()
    weekdays = timestamps.dt.dayofweek.value_counts().reindex(range(7), fill_value=0).sort_index()
    monday = timestamps[timestamps.dt.dayofweek == 0].dt.hour
    sunday = timestamps[timestamps.dt.dayofweek == 6].dt.hour
    hourly_mix = pd.DataFrame({
        "Monday": monday.value_counts(normalize=True).mul(100).reindex(range(24), fill_value=0),
        "Sunday": sunday.value_counts(normalize=True).mul(100).reindex(range(24), fill_value=0),
    })
    monthly = timestamps.dt.to_period("M").value_counts().sort_index()
    weather_counts = weather.value_counts()
    coords = data.loc[locations, ["Start_Lat", "Start_Lng"]].apply(pd.to_numeric)
    return summary, missing, city_counts, hourly, weekdays, hourly_mix, monthly, weather_counts, coords


def write_figures(results, output_dir):
    summary, missing, cities, hourly, weekdays, mix, monthly, weather, coords = results
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    def save(fig, name):
        fig.tight_layout()
        fig.savefig(output_dir / name, dpi=150, bbox_inches="tight")
        plt.close(fig)

    def horizontal(series, filename, title, xlabel):
        fig, ax = plt.subplots(figsize=(9, 5))
        series.sort_values().plot.barh(ax=ax, color=BURGUNDY)
        ax.set(title=title, xlabel=xlabel)
        save(fig, filename)

    horizontal(missing, "missingness.png", "Missing values in analysis fields", "% of records")
    if not cities.empty:
        horizontal(cities.head(15), "cities.png", "Top city/state combinations by report volume", "Records")
    if not weather.empty:
        horizontal(weather.head(15), "weather.png", "Weather conditions in reported records", "Records with known condition")
    fig, axes = plt.subplots(2, 1, figsize=(11, 7))
    hourly.plot.bar(ax=axes[0], color=BURGUNDY)
    axes[0].set(title="Reported start time by hour", xlabel="Hour as recorded", ylabel="Records")
    weekdays.index = list(calendar.day_abbr)
    weekdays.plot.bar(ax=axes[1], color=GRAY, rot=0)
    axes[1].set(title="Reported start time by weekday", xlabel="Weekday", ylabel="Records")
    save(fig, "time_patterns.png")

    fig, ax = plt.subplots(figsize=(10, 4))
    mix.plot(ax=ax, color=[BURGUNDY, GRAY], marker="o", markersize=2)
    ax.set(title="Within-day hourly distribution", xlabel="Hour as recorded", ylabel="% of valid timestamps on day")
    save(fig, "weekday_hourly_mix.png")

    if not monthly.empty:
        fig, ax = plt.subplots(figsize=(10, 4))
        monthly.plot(ax=ax, color=BURGUNDY, marker="o", markersize=3)
        ax.set(title="Reported records by year and month", xlabel="Month (edge months may be partial)", ylabel="Records")
        save(fig, "monthly.png")

    if not coords.empty:
        fig, ax = plt.subplots(figsize=(10, 5))
        density = ax.hexbin(coords["Start_Lng"], coords["Start_Lat"], gridsize=75,
                            bins="log", mincnt=1, cmap="magma")
        fig.colorbar(density, ax=ax, label="Records per bin (log color scale)")
        ax.set(title="Geographic concentration of reports", xlabel="Longitude", ylabel="Latitude")
        save(fig, "geographic_density.png")


def run(csv_path, output_dir):
    results = summarize(load_data(csv_path))
    output_dir = Path(output_dir)
    write_figures(results, output_dir)
    (output_dir / "summary.json").write_text(json.dumps(results[0], indent=2) + "\n")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="Local, independently obtained US Accidents CSV")
    parser.add_argument("--output", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    print(json.dumps(run(args.csv, args.output)[0], indent=2))
