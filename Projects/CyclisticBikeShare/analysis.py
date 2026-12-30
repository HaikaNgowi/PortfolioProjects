"""Reproducible trip-level analysis; historical study Apr 2020-Mar 2021."""
from pathlib import Path
import argparse
import json
import zipfile
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

MONTHS = pd.period_range("2020-04", "2021-03", freq="M").strftime("%Y%m")
COLUMNS = ["ride_id", "started_at", "ended_at", "member_casual", "rideable_type", "start_station_name"]

def load_month(folder, month):
    stem = f"{month}-divvy-tripdata"
    csv = folder / f"{stem}.csv"
    if csv.is_file():
        return pd.read_csv(csv, usecols=COLUMNS, dtype="string")
    archive = folder / f"{stem}.zip"
    with zipfile.ZipFile(archive) as z:
        matches = [n for n in z.namelist() if n.endswith(".csv") and not Path(n).name.startswith("._")]
        if len(matches) != 1:
            raise ValueError(f"Expected one data CSV in {archive.name}")
        with z.open(matches[0]) as f:
            return pd.read_csv(f, usecols=COLUMNS, dtype="string")

def clean(raw):
    data = raw.copy()
    audit = {"input_rows": len(data)}
    start = pd.to_datetime(data.started_at, format="mixed", errors="coerce")
    end = pd.to_datetime(data.ended_at, format="mixed", errors="coerce")
    data["started_at"] = start
    data["duration_min"] = (end - start).dt.total_seconds() / 60
    valid = (start.ge(pd.Timestamp("2020-04-01")) & start.lt(pd.Timestamp("2021-04-01"))
             & data.duration_min.gt(0) & data.member_casual.isin(["member", "casual"])
             & data.ride_id.notna() & data.ride_id.str.strip().ne("").fillna(False))
    audit["invalid_or_outside_period"] = int((~valid).sum())
    data = data.loc[valid].copy()
    # Drop exact duplicates, then exclude all distinct records with conflicting IDs.
    before = len(data)
    data = data.drop_duplicates()
    audit["exact_duplicates"] = before - len(data)
    conflict = data.ride_id.duplicated(keep=False)
    audit["conflicting_id_rows"] = int(conflict.sum())
    data = data.loc[~conflict].copy()
    data["month"] = data.started_at.dt.strftime("%Y-%m")
    data["weekday"] = data.started_at.dt.day_name()
    data["hour"] = data.started_at.dt.hour
    data["week"] = data.started_at.dt.to_period("W-SUN").dt.start_time
    data["bike_type"] = data.rideable_type.fillna("Unknown").str.strip().replace("", "Unknown")
    audit["eligible_rides"] = len(data)
    audit["missing_start_station"] = int(data.start_station_name.fillna("").str.strip().eq("").sum())
    assert audit["input_rows"] == sum(audit[k] for k in ("invalid_or_outside_period", "exact_duplicates", "conflicting_id_rows", "eligible_rides"))
    return data, audit

def summarize(data, output):
    output.mkdir(parents=True, exist_ok=True)
    summary = data.groupby("member_casual").duration_min.agg(rides="size", mean_minutes="mean", median_minutes="median")
    monthly = data.groupby(["month", "member_casual"]).size().unstack(fill_value=0)
    weekdays = data.groupby(["weekday", "member_casual"]).size().unstack(fill_value=0).reindex(
        ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"], fill_value=0)
    hourly = data.groupby(["hour", "member_casual"]).size().unstack(fill_value=0).reindex(range(24), fill_value=0)
    stations = data.loc[data.start_station_name.fillna("").str.strip().ne("")].groupby(
        ["member_casual","start_station_name"]).size().rename("rides").reset_index()
    stations = stations.sort_values(["member_casual","rides","start_station_name"], ascending=[True,False,True]).groupby("member_casual").head(10)
    for name, table in [("membership_summary", summary), ("monthly_rides", monthly), ("weekday_rides", weekdays),
                        ("hourly_rides", hourly), ("top_start_stations", stations)]:
        table.to_csv(output / f"{name}.csv", index=name != "top_start_stations")
    assert int(monthly.to_numpy().sum()) == len(data)
    assert int(weekdays.to_numpy().sum()) == len(data)
    assert int(hourly.to_numpy().sum()) == len(data)
    colors = {"casual": "#70233D", "member": "#465562"}
    fig, axes = plt.subplots(2, 2, figsize=(13, 8))
    for ax, table, title, ylabel in [
        (axes[0,0], monthly, "Monthly rides by rider type", "Rides"),
        (axes[0,1], weekdays, "Rides by weekday", "Rides"),
        (axes[1,0], hourly, "Rides by starting hour", "Rides"),
    ]:
        table.plot(ax=ax, kind="line" if ax is not axes[0,1] else "bar", **({"marker": "o"} if ax is not axes[0,1] else {}),
                   color=[colors.get(c, "#465562") for c in table.columns])
        ax.set(title=title, xlabel="", ylabel=ylabel)
        ax.tick_params(axis="x", labelrotation=30)
        ax.grid(axis="y", alpha=.15)
    summary[["mean_minutes", "median_minutes"]].plot.bar(ax=axes[1,1], color=["#70233D", "#465562"])
    axes[1,1].set(title="Ride duration: mean vs median", xlabel="", ylabel="Minutes")
    axes[1,1].tick_params(axis="x", labelrotation=0)
    fig.suptitle("Bike-share rider patterns | April 2020–March 2021", fontsize=16, fontweight="bold")
    fig.tight_layout()
    fig.savefig(output / "rider_patterns.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    # Recovered weekly, rideable-type and duration segmentation from the original R analysis.
    weekly = data.groupby(["week", "member_casual", "bike_type"], observed=True).duration_min.agg(
        rides="size", total_minutes="sum", mean_minutes="mean", median_minutes="median",
        min_minutes="min", max_minutes="max").reset_index()
    weekly.to_csv(output / "weekly_bike_type_rider.csv", index=False)
    assert weekly.rides.sum() == len(data)
    assert abs(weekly.total_minutes.sum() - data.duration_min.sum()) < .1
    bike_counts = weekly.pivot_table(index="week", columns="bike_type", values="rides", aggfunc="sum", fill_value=0)
    bike_minutes = weekly.pivot_table(index="week", columns="bike_type", values="total_minutes", aggfunc="sum", fill_value=0)
    rider_counts = weekly.pivot_table(index="week", columns="member_casual", values="rides", aggfunc="sum", fill_value=0)
    daily = data.groupby(data.started_at.dt.normalize()).size().reindex(
        pd.date_range("2020-04-01","2021-03-31"),fill_value=0)
    rolling = daily.rolling(28,min_periods=28).mean()
    fig, axes = plt.subplots(2,2,figsize=(14,8),layout="constrained")
    axes[0,0].plot(daily.index,daily,color="#B88F9F",alpha=.6,label="Daily")
    axes[0,0].plot(rolling.index,rolling,color="#70233D",label="28-day mean")
    axes[0,0].set(title="Daily ride volume and 28-day moving average",ylabel="Rides per day");axes[0,0].legend(frameon=False)
    for ax,table,title,ylabel in [(axes[0,1],bike_counts,"Weekly rides by bike type","Rides"),
                              (axes[1,0],rider_counts,"Weekly rides by rider type","Rides"),
                              (axes[1,1],bike_minutes,"Weekly duration by bike type","Total minutes")]:
        for c in table.columns:
            ax.plot(table.index,table[c],label=c)
        ax.set(title=title,ylabel=ylabel);ax.legend(frameon=False)
        ax.grid(alpha=.15)
    fig.suptitle("Weekly volume, equipment mix and ride duration",fontsize=16,fontweight="bold")
    fig.savefig(output / "weekly_rider_bike_mix.png",dpi=150)
    plt.close(fig)
    return summary

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    raw = pd.concat([load_month(args.data_dir, m) for m in MONTHS], ignore_index=True)
    data, audit = clean(raw)
    del raw
    print(summarize(data, args.output_dir).to_string())
    (args.output_dir / "quality_audit.json").write_text(json.dumps(audit, indent=2)+"\n")
    print(json.dumps(audit, indent=2))

if __name__ == "__main__":
    main()
