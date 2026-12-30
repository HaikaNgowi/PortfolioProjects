# US Traffic Accident Patterns — Exploratory Analysis

**Business question:** Where and when are reported road incidents concentrated, and which data-quality gaps should an operations or transport analyst investigate before allocating incident-response resources?

The original analysis examined a December 2020 vintage of the US Accidents dataset (1,516,064 records in the saved notebook). The refreshed analytical workflow preserves the location, timing, weather and completeness questions, grouping cities by state, parsing timestamps, and checking each analysis's usable records independently. It replaces the notebook-only interactive map with a static geographic density chart, and writes reusable PNGs rather than relying on Colab widgets.

## Original analysis: selected evidence

The original notebook's saved outputs are preserved below as historical evidence, not results from a new execution. They represent the original file and definitions; the refreshed code groups cities by **city and state**, which can change counts relative to the archived chart.

| Original city counts | Original weather counts |
| --- | --- |
| ![Archived city-name count chart](figures/original_city_counts.png) | ![Archived weather count chart](figures/original_weather_counts.png) |

- The saved city-name counts included Los Angeles (39,984) and Miami (36,233).
- The saved weather counts included Fair (465,252), Mostly Cloudy (193,595) and Clear (180,223).
- The original missingness analysis reported precipitation missing for approximately 33.7% of records and wind chill for 29.6%. [View original missingness chart.](figures/original_missingness.png)

Counts reflect reported records and reporting coverage, not exposure-adjusted accident rates. These results cannot establish that one city is more dangerous, that weather caused a crash, or that a specific time is safer for travel. A resource-allocation decision should also compare traffic exposure, severity, local reporting completeness and operational costs.

## Reproduce

1. Obtain the [US Accidents dataset on Kaggle](https://www.kaggle.com/sobhanmoosavi/us-accidents) independently, subject to its access and use terms. The source data is not bundled. The original file was named `US_Accidents_Dec20_updated.csv`; a different dataset edition can produce different results.
2. Save your CSV locally in `data/`.
3. From this folder, install dependencies and run:

```shell
python -m pip install -r requirements.txt
python analysis.py data/US_Accidents_Dec20_updated.csv
```

Use your actual filename if different. Open [the notebook](us-accidents-analysis.ipynb) for an explanation of the workflow. The script produces seven static charts (where the relevant fields contain valid data) and a JSON summary under `outputs/`. The original cached charts remain separate under `figures/`.

**Verification:** The updated code has been validated on a small, fictional test fixture that checks missing data, timestamps, city/state grouping, and portable chart generation. The original CSV was not supplied for this cleanup, so the full dataset has not been rerun. No new historical metrics have been claimed.

## Dataset acknowledgements

Moosavi, S., Samavatian, M.H., Parthasarathy, S., and Ramnath, R. (2019). *A Countrywide Traffic Accident Dataset*.

Moosavi, S., Samavatian, M.H., Parthasarathy, S., Teodorescu, R., and Ramnath, R. (2019). *Accident Risk Prediction based on Heterogeneous Sparse Data: New Dataset and Insights.* ACM SIGSPATIAL.
