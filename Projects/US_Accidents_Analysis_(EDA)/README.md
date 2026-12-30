# US Traffic Accidents | Exploratory Data Analysis

**Business question:** Where and when are reported road incidents concentrated, and where do reporting gaps limit the evidence for transportation or incident-response planning?

The original analysis examined 1,516,064 records in a December 2020-vintage US Accidents file. This revised workflow restores the original data-quality, city-volume, temporal, geographic and weather explorations, while improving their reproducibility and methodological interpretation. It examines multiple independent reporting denominators rather than discarding every incomplete row.

## Original evidence

These figures are **saved outputs of the original notebook**, not a new run. The older city counts combine identical names across states; some legacy plots use density rather than counts. They document the original exploration, not the refreshed script's outputs.

| Data quality | City volume |
|---|---|
| ![Saved missingness chart](figures/archive/original_missingness.png) | ![Saved city-volume chart](figures/archive/original_city_counts.png) |

| Time | Weather |
|---|---|
| ![Saved hour chart](figures/archive/original_hour.png) | ![Saved weather chart](figures/archive/original_weather_counts.png) |

- Original saved missingness: precipitation 33.7%, wind chill 29.6%, house number 69.0%. Missingness limits individual analyses, but does not necessarily invalidate an entire record.
- Original city-name counts: Los Angeles 39,984 and Miami 36,233; 10,657 nonmissing distinct city names and 1,167 city names with only one recorded incident. The low volume is a prompt to investigate coverage, not evidence of missing records or lower risk.
- The original weather frequency table recorded Fair (465,252), Mostly Cloudy (193,595), and Clear (180,223) as its top three labels. A recorded condition does not establish a causal factor or conditional risk.
- Additional historical plots: [city volume distribution](figures/archive/original_city_volume_histogram.png), [high-volume cities](figures/archive/original_high_count_cities.png), [low-volume cities](figures/archive/original_low_count_cities.png), [weekday](figures/archive/original_weekday.png), [Monday hourly density](figures/archive/original_monday.png), [Sunday hourly density](figures/archive/original_sunday.png), [2019 month density](figures/archive/original_2019_months.png), [2020 month density](figures/archive/original_2020_months.png), [weather-label frequency distribution](figures/archive/original_weather_frequency_histogram.png). The original month charts normalize each year's distribution, and should not be read as absolute year-over-year counts.

## Analysis workflow

| Area | Analytical method | Example output |
|---|---|---|
| Data-quality audit | Profile every source field in chunks; missing counts/percentages; time, coordinate and optional duplicate-ID validity | Completeness chart and summary |
| City distribution | City/state and legacy city-name groupings; high/low volume at 1,000 records; log-spaced histograms and volume tiers | Top locations, distributions, sparse groups |
| Coverage investigation | Compare recorded New York and Los Angeles volumes and reported severity composition | City comparison and severity percentages |
| Time | Hour and weekday counts; separate Monday/Sunday denominators; full year-month history and annual comparisons | Hourly profile, calendar-month series |
| Geography | Validate coordinate bounds and aggregate into hexagonal bins | Static geographic density chart |
| Weather | Preserve source weather labels; frequency and long-tail checks | Top conditions and log frequency histogram |

The [notebook](us-accidents-analysis.ipynb) exposes the Python logic and guided analytical steps. [analysis.py](analysis.py) provides the same calculations as a reproducible command-line workflow. See [restoration audit](RESTORATION_AUDIT.md) for a mapping from the original notebook to the refreshed implementation.

## Reproduce

1. Obtain the [US Accidents dataset on Kaggle](https://www.kaggle.com/sobhanmoosavi/us-accidents) independently, under the applicable access and use terms. No source data is bundled. The original file was named `US_Accidents_Dec20_updated.csv`; a different dataset edition may produce different counts and coverage.
2. Save the CSV locally in `data/`.
3. From this folder run, replacing the filename if needed:

```shell
python -m pip install -r requirements.txt
python analysis.py data/US_Accidents_Dec20_updated.csv
```

Up to 15 charts are generated under `outputs/figures/`, with aggregate CSVs under `outputs/tables/` and `outputs/summary.json`. Charts depending on unavailable data, such as severity, are omitted. The notebook can also be opened with `jupyter notebook` to examine and execute the code by stage.

To run the fictional-fixture checks:

```shell
python -m unittest -v test_analysis.py
```

**Verification status:** The revised calculations and chart-generation logic are tested on fictional fixtures only. The historical CSV was not available, so the refreshed workflow has not been executed against the real source and no new real-data findings are claimed. Historical charts remain separate in `figures/archive/`.

## Decision-use limitations

Reported counts cannot establish that one city is more dangerous, a weather condition caused a crash, or a time window is safer. Traffic exposure, reporting coverage, severity definitions, source changes, and seasonal or partial-period coverage must be investigated before making comparisons or allocating resources. Duplicate IDs are audited rather than automatically deleted without provenance. Timestamps are interpreted as recorded local values, not timezone-adjusted.

## Dataset acknowledgements

Moosavi, S., Samavatian, M.H., Parthasarathy, S., and Ramnath, R. (2019). *A Countrywide Traffic Accident Dataset*.

Moosavi, S., Samavatian, M.H., Parthasarathy, S., Teodorescu, R., and Ramnath, R. (2019). *Accident Risk Prediction based on Heterogeneous Sparse Data: New Dataset and Insights.* ACM SIGSPATIAL.
