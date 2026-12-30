# Hospital Readmission Analysis

An educational analytics case study using historical hospital encounter records to examine whether routinely recorded encounter information helps distinguish cases with recorded readmission within 30 days of discharge.

## Approach

- **Data:** UCI Diabetes 130-US Hospitals for Years 1999–2008, Clore, Cios, DeShazo & Strack (2014), [DOI 10.24432/C5230J](https://doi.org/10.24432/C5230J), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The original data is not bundled in this repository.
- **Unit:** each row represents an encounter, not necessarily a distinct patient. The positive outcome is the original `readmitted == "<30"` label; late/no readmission is negative. Recorded deaths and hospice discharges are excluded based on the provided disposition codes.
- **Evaluation:** 80/20 split by patient ID (not by encounter), with seed 42, no patient overlap. The label, identifiers and discharge disposition are not model features. Categorical encoding, missing value handling and numeric standardization are learned only from training data.
- **Model:** class-weighted logistic regression for an interpretable benchmark using a fixed feature set available by discharge. Class weighting addresses imbalance without changing test prevalence. Scores are not calibrated risk probabilities.
- **Metrics:** ROC AUC, average precision relative to prevalence, precision, recall, balanced accuracy and confusion matrix at a fixed 0.50 score threshold. No threshold tuning was performed on the holdout.

## Results

The verified run used 101,766 encounters, of which 99,343 remained after cohort exclusions. The held-out set contains 19,802 encounters from 13,998 distinct patients, with zero shared patients between training and testing.

| Measure | Held-out result |
|---|---:|
| Recorded 30-day readmission prevalence / no-skill AP | 11.19% |
| ROC AUC | 0.629 |
| Average precision | 0.194 |
| Precision at 0.50 | 16.63% |
| Recall at 0.50 | 49.46% |
| Balanced accuracy at 0.50 | 59.11% |

The model ranks positive cases better than chance, but discrimination is modest and the illustrative threshold produces numerous false positives (5,495) while missing 1,120 of 2,216 positive encounters. This is evidence for evaluating model limitations, not for deployment.

![Held-out ROC and precision-recall curves](images/heldout_performance.png)

![Classification outcomes at a fixed score threshold](images/threshold_outcomes.png)

## Reproduce

Run from this folder using Python 3.11 or 3.12:

```bash
python -m pip install -r requirements.txt
python analysis.py
```

The script downloads the official UCI archive directly. To work offline, download the original ZIP from [UCI](https://archive.ics.uci.edu/dataset/296/diabetes-130-us-hospitals-for-years-1999-2008), then run `python analysis.py --data /path/to/archive.zip`. A local original CSV is also accepted. Outputs consist only of aggregate metrics and static charts in `images/`. The metric file includes the data checksum, seed and library version.

Explore the same workflow interactively in `healthcare_readmission.ipynb` (requires Jupyter, e.g. `python -m pip install notebook`). The optional aggregate dashboard runs with `python -m pip install -r requirements-app.txt` and `python -m streamlit run app.py`.

## Limitations

Patient-grouped testing avoids patient overlap but does not establish temporal or external hospital validity. The historical data reflects recorded readmission outcomes, not every possible return to care. Results are associational, not causal. No calibration, prospective validation, fairness audit or clinical deployment is claimed. The model is a portfolio demonstration and should not be used to make patient decisions.

## Extended analysis and model comparison

The original notebook also explored age groups, number of medications, broad ICD-9 diagnosis categories, random forest, gradient boosting and feature importance. Those analytical sections are restored in [the notebook](healthcare_readmission.ipynb) and [detailed_analysis.py](detailed_analysis.py), without restoring the original label leakage or row-level split.

```bash
python detailed_analysis.py
# or: python detailed_analysis.py --data /path/to/official.zip
python -m unittest -v
```

The descriptive visuals use rates alongside encounter counts for age, medications and each diagnosis position (1–3). The most common diagnosis groups are shown, and groups with fewer than 50 encounters are omitted from published aggregates. Rates are descriptive, not treatment effects.

![Age, medications, primary and secondary diagnosis](images/cohort_patterns.png)
![Third diagnosis](images/third_diagnosis.png)

On the same patient-grouped holdout, three fixed model families produce the following results:

| Fixed model | ROC AUC | Average precision | Precision @0.50 | Recall @0.50 |
|---|---:|---:|---:|---:|
| Logistic regression | 0.629 | 0.194 | 0.166 | 0.495 |
| Random forest | 0.632 | 0.192 | 0.164 | 0.503 |
| Gradient boosting | 0.633 | 0.197 | 0.166 | 0.498 |

All three have similarly modest performance. The holdout was not used for model or threshold tuning. Random forest permutation importance measures changes in held-out average precision after shuffling original columns; it is a descriptive model diagnostic, not causal evidence or a model-selection step.

![Model comparison](images/model_comparison.png)
![Permutation importance for random forest](images/feature_importance.png)

The [aggregate model metrics](images/model_comparison.json), [cohort tables](images/cohort_patterns.json), and [feature importance results](images/feature_importance.json) are reproducible from the UCI source without including encounter-level records.
