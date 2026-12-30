"""Exploratory analysis of reported traffic incidents; counts are not risk rates."""
from pathlib import Path
import argparse
import calendar
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

FIELDS = ["ID", "Severity", "City", "State", "Start_Time", "Start_Lat",
          "Start_Lng", "Weather_Condition"]
REQUIRED = set(FIELDS) - {"ID", "Severity"}
BURGUNDY = "#70233D"
GRAY = "#24262B"
CITY_THRESHOLD = 1000
COMPARISON_CITIES = ("Los Angeles, CA", "New York, NY")


def load_and_profile(csv_path, chunksize=100_000):
    """Profile every source field in chunks, retain only fields used in analysis."""
    header = pd.read_csv(csv_path, nrows=0).columns
    missing_fields = REQUIRED - set(header)
    if missing_fields:
        raise ValueError(f"Missing required source columns: {sorted(missing_fields)}")
    included = [field for field in FIELDS if field in header]
    null_counts = pd.Series(0, index=header, dtype="int64")
    row_count = 0
    frames = []
    for chunk in pd.read_csv(csv_path, chunksize=chunksize, low_memory=False):
        null_counts += chunk.isna().sum()
        row_count += len(chunk)
        frames.append(chunk[included].copy())
    if not row_count:
        raise ValueError("Input CSV contains no records")
    data = pd.concat(frames, ignore_index=True)
    profile = pd.DataFrame({"missing_records": null_counts,
                            "missing_percent": 100 * null_counts / row_count})
    return data, profile.sort_values("missing_percent", ascending=False)


def summarize(data, profile):
    """Use independent denominators for each dimension; retain unknowns in audit."""
    times = pd.to_datetime(data["Start_Time"], errors="coerce", format="mixed")
    # Source timestamps are local/naive: do not convert time zones or infer exposure.
    if not pd.api.types.is_datetime64_any_dtype(times):
        raise ValueError("Expected local/naive source timestamps; normalize any mixed offsets explicitly first")
    places = data["City"].astype("string").str.strip().replace("", pd.NA).str.cat(
        data["State"].astype("string").str.strip().str.upper().replace("", pd.NA), sep=", ")
    city_counts = places.value_counts()
    original_city_counts = data["City"].dropna().value_counts()
    city_tiers = pd.DataFrame({
        "tier": ["1", "2–99", "100–999", "1000+"],
        "locations": [int((city_counts == 1).sum()),
                      int(city_counts.between(2, 99).sum()),
                      int(city_counts.between(100, CITY_THRESHOLD - 1).sum()),
                      int((city_counts >= CITY_THRESHOLD).sum())],
        "records": [int(city_counts[city_counts == 1].sum()),
                    int(city_counts[city_counts.between(2, 99)].sum()),
                    int(city_counts[city_counts.between(100, CITY_THRESHOLD - 1)].sum()),
                    int(city_counts[city_counts >= CITY_THRESHOLD].sum())],
    }).set_index("tier")
    comparison = pd.DataFrame({"records": [int(city_counts.get(city, 0))
                                          for city in COMPARISON_CITIES]},
                              index=pd.Index(COMPARISON_CITIES, name="city_state"))
    # Optional, reported severity is a source category, not injury severity.
    severity = pd.DataFrame()
    if "Severity" in data:
        severity_values = pd.to_numeric(data["Severity"], errors="coerce")
        severity = pd.crosstab(places, severity_values).reindex(COMPARISON_CITIES, fill_value=0)
        severity.index.name = "city_state"
        comparison["known_severity"] = severity.sum(axis=1).astype(int)
    hourly = times.dt.hour.value_counts().reindex(range(24), fill_value=0).sort_index()
    weekday = times.dt.dayofweek.value_counts().reindex(range(7), fill_value=0).sort_index()
    mix = {}
    day_denominators = {}
    for day, index in [("Monday", 0), ("Sunday", 6)]:
        selected = times.loc[times.dt.dayofweek == index].dt.hour
        day_denominators[day] = len(selected)
        mix[day] = selected.value_counts(normalize=True).reindex(range(24), fill_value=0).mul(100)
        if not len(selected):
            mix[day] = pd.Series(float("nan"), index=range(24))
    hourly_mix = pd.DataFrame(mix)
    valid_times = times.dropna()
    monthly = valid_times.dt.to_period("M").value_counts().sort_index()
    if not monthly.empty:
        # Preserve unknown/unreported gaps as NaN, not assumed zero.
        monthly = monthly.reindex(pd.period_range(monthly.index.min(), monthly.index.max(), freq="M"))
    # Restore the original 2019/2020 comparison, restricted to observed months.
    # Other editions can be compared by any available years via this pivot.
    year_month = (valid_times.groupby([valid_times.dt.month, valid_times.dt.year]).size()
                  .unstack().reindex(range(1, 13)))
    weather = data["Weather_Condition"].astype("string").str.strip().replace("", pd.NA).value_counts()
    lat = pd.to_numeric(data["Start_Lat"], errors="coerce")
    lng = pd.to_numeric(data["Start_Lng"], errors="coerce")
    valid_coords = lat.between(-90, 90) & lng.between(-180, 180)
    coords = pd.DataFrame({"lat": lat[valid_coords], "lng": lng[valid_coords]})
    summary = {
        "records": len(data),
        "source_columns": len(profile),
        "valid_times": int(times.notna().sum()),
        "invalid_or_missing_times": int(times.isna().sum()),
        "known_city_and_state": int(places.notna().sum()),
        "distinct_city_state_groups": len(city_counts),
        "distinct_original_city_names": len(original_city_counts),
        "locations_at_least_1000_records": int((city_counts >= CITY_THRESHOLD).sum()),
        "percent_locations_at_least_1000_records": float((city_counts >= CITY_THRESHOLD).mean() * 100) if len(city_counts) else None,
        "locations_with_one_record": int((city_counts == 1).sum()),
        "known_weather": int(weather.sum()),
        "distinct_weather_labels": len(weather),
        "weather_labels_with_one_record": int((weather == 1).sum()),
        "weather_labels_with_four_records": int((weather == 4).sum()),
        "valid_coordinates": int(valid_coords.sum()),
        "earliest_timestamp": str(times.min()),
        "latest_timestamp": str(times.max()),
        "monday_records": day_denominators["Monday"],
        "sunday_records": day_denominators["Sunday"],
    }
    if "ID" in data:
        # Count duplicates rather than silently dropping records without provenance.
        summary["missing_ids"] = int(data["ID"].isna().sum())
        summary["repeated_nonmissing_id_rows_beyond_first"] = int(data["ID"].dropna().duplicated().sum())
    return {"summary": summary, "missingness": profile, "city_counts": city_counts,
            "legacy_city_name_counts": original_city_counts, "city_volume_tiers": city_tiers,
            "comparison_city_counts": comparison, "comparison_city_severity": severity,
            "hourly_counts": hourly, "weekday_counts": weekday, "weekday_hourly_mix": hourly_mix,
            "monthly_counts": monthly, "year_month_counts": year_month,
            "weather_counts": weather, "rare_weather_labels": weather[weather <= 4],
            "coordinates": coords}


def write_tables(results, output_dir):
    """Export aggregates, not street addresses, raw IDs or individual coordinates."""
    output_dir = Path(output_dir)
    tables = output_dir / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    for name, table in results.items():
        if name in {"summary", "coordinates"}:
            continue
        table.to_csv(tables / f"{name}.csv")
    (output_dir / "summary.json").write_text(json.dumps(results["summary"], indent=2) + "\n")


def write_figures(results, output_dir):
    """Every figure is a portable PNG; sparse comparisons are omitted, not invented."""
    folder = Path(output_dir) / "figures"
    folder.mkdir(parents=True, exist_ok=True)

    def save(fig, name):
        fig.tight_layout()
        fig.savefig(folder / (name + ".png"), dpi=150, bbox_inches="tight")
        plt.close(fig)

    def horizontal(series, filename, title, xlabel):
        if series.empty:
            return
        fig, ax = plt.subplots(figsize=(9, 5.5))
        series.sort_values().plot.barh(ax=ax, color=BURGUNDY)
        ax.set(title=title, xlabel=xlabel, ylabel="")
        save(fig, filename)

    def log_frequency(series, filename, title, xlabel, ylabel):
        if series.empty:
            return
        fig, ax = plt.subplots(figsize=(8, 4.5))
        edges = np.geomspace(1, max(1.01, series.max() + 1), 20)
        ax.hist(series, bins=edges, color=BURGUNDY, edgecolor="white")
        ax.set_xscale("log")
        ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
        save(fig, filename)

    missing = results["missingness"]["missing_percent"]
    horizontal(missing[missing.gt(0)].head(20), "01_missingness",
               "Top source fields with missing values", "% of source records")
    cities = results["city_counts"]
    horizontal(cities.head(20), "02_top_city_state", "Top city/state combinations by report volume", "Reported records")
    horizontal(results["legacy_city_name_counts"].head(20), "03_legacy_city_names",
               "City-name-only counts (legacy comparison; states pooled)", "Reported records")
    log_frequency(cities, "04_city_volume_distribution", "Distribution of city/state report volumes",
                  "Reports per location (log scale)", "Number of locations")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, group, title in zip(axes, [cities[cities.lt(CITY_THRESHOLD)], cities[cities.ge(CITY_THRESHOLD)]],
                                ["Below 1,000 reports", "At least 1,000 reports"]):
        if len(group):
            ax.hist(group, bins=15, color=BURGUNDY, edgecolor="white")
        else:
            ax.text(.5, .5, "No observed locations", ha="center", va="center", transform=ax.transAxes)
        ax.set(title=title, xlabel="Reports per location", ylabel="Locations")
    save(fig, "05_city_volume_groups")
    tiers = results["city_volume_tiers"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, column, label in zip(axes, ["locations", "records"], ["Locations", "Records"]):
        tiers[column].plot.bar(ax=ax, color=GRAY, rot=0)
        ax.set(title=label + " by report-volume tier", xlabel="Reports per city/state", ylabel=label)
    save(fig, "06_city_volume_tiers")

    comparison = results["comparison_city_counts"]
    fig, ax = plt.subplots(figsize=(8, 4))
    comparison["records"].plot.bar(ax=ax, color=BURGUNDY, rot=0)
    ax.set(title="Coverage check: New York and Los Angeles", xlabel="", ylabel="Reported records")
    save(fig, "07_comparison_cities")
    severity = results["comparison_city_severity"]
    if not severity.empty and severity.to_numpy().sum():
        known = severity.sum(axis=1).replace(0, np.nan)
        scaled = severity.div(known, axis=0).mul(100)
        fig, ax = plt.subplots(figsize=(8, 4))
        scaled.plot.bar(ax=ax, rot=0, stacked=True)
        ax.set(title="Recorded severity composition (known values only)", xlabel="", ylabel="% of known severity records")
        save(fig, "08_comparison_severity")

    hourly = results["hourly_counts"]
    weekday = results["weekday_counts"].copy()
    weekday.index = list(calendar.day_abbr)
    fig, axes = plt.subplots(2, 1, figsize=(10, 7))
    hourly.plot.bar(ax=axes[0], color=BURGUNDY, rot=0)
    axes[0].set(title="Reports by local hour as recorded", xlabel="Hour", ylabel="Records")
    weekday.plot.bar(ax=axes[1], color=GRAY, rot=0)
    axes[1].set(title="Reports by day of week", xlabel="Weekday", ylabel="Records")
    save(fig, "09_time_patterns")
    mix = results["weekday_hourly_mix"]
    if mix.notna().any().any():
        fig, ax = plt.subplots(figsize=(10, 4))
        mix.plot(ax=ax, color=[BURGUNDY, GRAY], marker="o", markersize=2)
        ax.set(title="Hourly composition: Monday vs Sunday", xlabel="Hour as recorded", ylabel="% of that day's valid records")
        save(fig, "10_monday_sunday_mix")
    monthly = results["monthly_counts"]
    if not monthly.empty:
        fig, ax = plt.subplots(figsize=(10, 4))
        monthly.plot(ax=ax, marker="o", markersize=2, color=BURGUNDY)
        ax.set(title="Reports over time (unobserved months left blank)", xlabel="Year-month", ylabel="Reported records")
        save(fig, "11_monthly_timeline")
    year_month = results["year_month_counts"]
    if not year_month.empty:
        years = [year for year in (2019, 2020) if year in year_month.columns]
        if not years:
            years = list(year_month.columns[-2:])
        fig, ax = plt.subplots(figsize=(9, 4))
        for year in years:
            ax.plot(year_month.index, year_month[year], label=str(year), marker="o")
        ax.set_xticks(range(1, 13), labels=list(calendar.month_abbr)[1:])
        ax.set(title="Monthly reports: selected years (coverage may differ)", xlabel="Calendar month", ylabel="Reported records")
        ax.legend()
        save(fig, "12_year_month_comparison")

    coords = results["coordinates"]
    if not coords.empty:
        fig, ax = plt.subplots(figsize=(10, 5))
        chart = ax.hexbin(coords["lng"], coords["lat"], gridsize=75, bins="log", mincnt=1, cmap="magma")
        fig.colorbar(chart, ax=ax, label="Records per bin (log color scale)")
        ax.set(title="Geographic concentration of reported records", xlabel="Longitude", ylabel="Latitude")
        save(fig, "13_geographic_density")
    weather = results["weather_counts"]
    horizontal(weather.head(20), "14_weather_counts", "Most frequently recorded weather labels", "Reported records with known weather")
    log_frequency(weather, "15_weather_label_distribution", "Distribution of weather-label frequencies",
                  "Reports per weather label (log scale)", "Number of weather labels")


def run(csv_path, output_dir):
    data, profile = load_and_profile(csv_path)
    results = summarize(data, profile)
    write_tables(results, output_dir)
    write_figures(results, output_dir)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="Local, independently obtained US Accidents CSV")
    parser.add_argument("--output", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    print(json.dumps(run(args.csv, args.output)["summary"], indent=2))
