# Original-to-refreshed analytical audit

The original notebook contained 100 cells, 18 saved PNG charts and one interactive map. Several cells were setup commands, raw rows, repeated operations, or visual experiments. The goal is to preserve distinct analytical decisions, code and usable visual evidence rather than replicate duplicate cells or unsafe interpretations.

| Original notebook cells (0-based) | Original analytical detail | Restored/retained |
|---|---|---|
| 3–14 | Kaggle download, load and inspect | Explicit reader-provided CSV, chunked profiling, source column/row counts, actual schema check; no automatic sign-in/download |
| 15–20 | Full missingness profile | All fields (not only six analysis columns), missing counts/percentages, top-20 chart, archived plot |
| 21–30 | City counts, top 20, New York vs Los Angeles investigation | Original pooled names and new city/state grain, tracked missingness, comparative volumes and optional recorded severity breakdown; original city chart retained |
| 31–45 | City volume distribution, high/low threshold 1,000, singleton counts | Log-spaced distribution, separate high/low charts, explicit tiers and share; three distinct archived distribution charts retained |
| 46–62 | Temporal patterns, hourly/day-of-week histograms, Monday vs Sunday | Exact integer time categories, independently normalized day profiles with denominators, archived hour/weekday/Monday/Sunday charts |
| 63–69 | Calendar months, 2019 and 2020 | Full timeline with unobserved months blank; year-by-month comparison of raw record counts. Old cell 64 plotted Mondays only despite a general month heading, so that chart is not carried forward. 2019/2020 legacy density charts remain archived, not compared as absolute counts |
| 70–84 | Scatter, interactive sample heatmap | Validated coordinate pairs, static hexbin density. No individual sampled coordinates, raw rows or third-party map tiles distributed |
| 85–96 | Weather-label counts, top 20, frequency histogram, rare labels | Original string categories, explicit unknown count, log frequency chart and rare-label table; two archived weather charts |
| 97–99 | Interpretation, citations and commit | Source acknowledgements and coverage/causality limits; removed old external notebook publishing call |

**Restored visual evidence:** 13 distinct PNGs directly extracted from original saved outputs. Remaining five original PNGs were overlapping/repeated density experiments (33, 40, 52), the mislabelled Monday-only month chart (64), or the sampled-coordinate scatter (75). The interactive map is replaced by static density. The exported original figures are not recreated from undocumented values.

**New code structure:** 15 distinct reproducible chart-generation paths; chunked full-field profiling; multiple granular aggregate tables; 4 fictional-fixture tests. New chart output will appear only after running on the supplied CSV. No source-level records or credentials are bundled.
