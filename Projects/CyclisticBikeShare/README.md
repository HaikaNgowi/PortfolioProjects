# Cyclistic Bike Share: Rider Patterns

**Business question:** How do casual trips and member trips differ, and when might membership-oriented outreach be most relevant?

This refresh accompanies the [original 2021 R case study (PDF)](CyclisticBikeShare.pdf). The original report is retained as historical work; the updated Python pipeline reproduces the April 2020–March 2021 study window using the original monthly public files, without personal computer paths or notebook-dependent charts.

## Findings

The 12 monthly files contain 3,489,748 records. After checking the study window, valid rider types, identifiers and positive trip durations, 3,478,810 trips remain. No duplicate selected records or conflicting ride IDs remained during the audit. Missing station names are not grounds for excluding otherwise valid rides from membership, time, and duration summaries.

| Rider type | Trips | Median duration | Mean duration | Weekend share of trips |
|---|---:|---:|---:|---:|
| Member | 2,051,851 | 11.5 min | 16.1 min | 28.7% |
| Casual | 1,426,959 | 21.2 min | 45.0 min | 41.9% |

Casual trips have a longer typical duration and a greater weekend concentration than member trips. Both groups peak at 5 p.m. in aggregate, and August 2020 has the highest monthly trip volume. A weekend-focused membership campaign is a hypothesis to evaluate with conversion data, not an established causal finding.

![Verified aggregate ride patterns, by month, weekday, hour and duration](figures/rider_patterns.png)

## Reproducibility

Download the twelve month archives 202004 through 202103 from the [official trip history page](https://divvybikes.com/system-data), subject to its [data license](https://divvybikes.com/data-license-agreement). Save them in a local data folder using the original filenames (ZIP or extracted CSV). The raw dataset is not included or redistributed.

Run from this directory:

```bash
python -m pip install -r requirements.txt
python analysis.py --data-dir data
python -m unittest -v
```

The script validates dates and IDs, removes duplicate selected records and excludes conflicting IDs, retains non-station trips in overall counts, and writes separate monthly, weekday, hourly, rider-type and station aggregates. It includes reconciliation assertions and an illustrative fixture test. The [quality audit](figures/quality_audit.json) and chart come from the verified full historical run.

## Limits

The unit is a trip, not an identifiable person. Station results exclude the 122,126 eligible rides without a start station name, but those rides are included in non-station results. Durations use the supplied local timestamps; no timezone correction or upper duration exclusion is imposed. Mean durations are sensitive to outliers, so medians are reported alongside means. The period overlaps pandemic-era travel changes and cannot establish present-day patterns or individual membership conversion. This independent educational analysis is not affiliated with or endorsed by the data provider.

## Original R analysis: restored source

The original PDF contains weekly trip volume, hourly counts, equipment mix, weekly minutes by bike type, rider segmentation, and a purported 28-day moving average. The portable [R source](analysis.R) restores the analyses with the original study dates, using relative input/output locations instead of personal Mac paths. It also corrects the moving-average calculation (a rolling average of actual daily trip counts) and preserves valid trips without a station name for non-station metrics.

To recreate the original analytical approach in R, install the packages listed at the top of the script and run:

```bash
Rscript analysis.R data r_outputs
```

The refreshed [Python pipeline](analysis.py) now also produces a weekly member × bike-type table with trip count, total minutes, mean, median, minimum and maximum duration. Its reconciliations check that every eligible ride and its duration are represented in the weekly aggregates. A second visual displays daily counts and their true 28-day moving average, weekly rider and bike-type volumes, and weekly duration by bike type.

The R source is an independently readable reconstruction from the original PDF; R was not available in the verification environment, so the R script has not been executed here. The Python counterpart is the execution-verified workflow. Raw monthly trip records are not included.

The extended Python analysis was rerun on all twelve official archives and exactly reproduces the prior quality audit and first visual. Weekly totals reconcile to 3,478,810 eligible trips. The [weekly aggregate table](figures/weekly_bike_type_rider.csv) and visual below are generated from that verified run.

![Daily moving average, weekly rider and equipment mix, weekly duration](figures/weekly_rider_bike_mix.png)
