"""Reproduce a held-out encounter-level readmission benchmark on public UCI data."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score, balanced_accuracy_score, confusion_matrix,
    precision_recall_curve, precision_score, recall_score, roc_auc_score, roc_curve,
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parent
SOURCE = "https://archive.ics.uci.edu/static/public/296/diabetes+130-us+hospitals+for+years+1999-2008.zip"
SEED = 42
NUMERIC = ["time_in_hospital", "num_lab_procedures", "num_procedures", "num_medications",
           "number_outpatient", "number_emergency", "number_inpatient", "number_diagnoses"]
CATEGORICAL = ["age", "admission_type_id", "admission_source_id", "A1Cresult",
               "max_glu_serum", "diabetesMed", "change"]
FEATURES = NUMERIC + CATEGORICAL
# Exclude recorded deaths and hospice discharges; mapping supplied in official ZIP.
EXCLUDED_DISPOSITIONS = {11, 13, 14, 19, 20, 21}

def load_data(path=None):
    if path is None:
        with urlopen(SOURCE, timeout=90) as response:
            blob = response.read()
        with ZipFile(io.BytesIO(blob)) as z:
            raw = z.read("diabetic_data.csv")
    elif Path(path).suffix.lower() == ".zip":
        with ZipFile(path) as z:
            raw = z.read("diabetic_data.csv")
    else:
        raw = Path(path).read_bytes()
    return pd.read_csv(io.BytesIO(raw), na_values=["?"], low_memory=False), hashlib.sha256(raw).hexdigest()

def prepare(data):
    required = set(FEATURES + ["encounter_id", "patient_nbr", "readmitted", "discharge_disposition_id"])
    if not required <= set(data):
        raise ValueError(f"Missing required columns: {sorted(required-set(data))}")
    if data["encounter_id"].duplicated().any() or data["patient_nbr"].isna().any():
        raise ValueError("Encounter duplication or missing patient identifiers")
    if not set(data["readmitted"].unique()) <= {"<30", ">30", "NO"}:
        raise ValueError("Unexpected outcome label")
    cohort = data.loc[~data.discharge_disposition_id.isin(EXCLUDED_DISPOSITIONS)].copy()
    X = cohort[FEATURES].copy()
    X[CATEGORICAL] = X[CATEGORICAL].astype(str).replace("nan", np.nan)
    y = cohort["readmitted"].eq("<30").astype(int)
    groups = cohort["patient_nbr"]
    assert not {"readmitted", "patient_nbr", "encounter_id", "discharge_disposition_id"} & set(X)
    return X, y, groups

def fit_model(X, y, groups):
    split = GroupShuffleSplit(n_splits=1, test_size=.2, random_state=SEED)
    train, test = next(split.split(X, y, groups))
    assert not set(groups.iloc[train]) & set(groups.iloc[test])
    preprocessing = ColumnTransformer([
        ("numeric", Pipeline([("fill", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), NUMERIC),
        ("category", Pipeline([("fill", SimpleImputer(strategy="constant", fill_value="Unknown")),
                               ("encode", OneHotEncoder(handle_unknown="ignore"))]), CATEGORICAL)
    ])
    model = Pipeline([("prepare", preprocessing),
                      ("model", LogisticRegression(class_weight="balanced", max_iter=1000, random_state=SEED))])
    model.fit(X.iloc[train], y.iloc[train])
    score = model.predict_proba(X.iloc[test])[:, 1]
    return model, train, test, score

def evaluate(y, score):
    flag = (score >= .5).astype(int) # fixed demonstration threshold, not clinically optimized
    tn, fp, fn, tp = confusion_matrix(y, flag, labels=[0, 1]).ravel()
    return {"prevalence": float(y.mean()), "roc_auc": roc_auc_score(y, score),
            "average_precision": average_precision_score(y, score),
            "precision_at_0_5": precision_score(y, flag, zero_division=0),
            "recall_at_0_5": recall_score(y, flag, zero_division=0),
            "balanced_accuracy_at_0_5": balanced_accuracy_score(y, flag),
            "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)}}

def save_visuals(y, score, metrics, out):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.spines.top": False,
                         "axes.spines.right": False, "figure.facecolor": "#F7F4F5"})
    burgundy, charcoal = "#70233D", "#24262B"
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), layout="constrained")
    fpr, tpr, _ = roc_curve(y, score)
    p, r, _ = precision_recall_curve(y, score)
    axes[0].plot(fpr, tpr, color=burgundy, lw=2.5, label=f"ROC AUC {metrics['roc_auc']:.3f}")
    axes[0].plot([0, 1], [0, 1], "--", color="#73737A", label="Chance")
    axes[0].set(xlabel="False-positive rate", ylabel="True-positive rate", title="Discrimination")
    axes[1].plot(r, p, color=burgundy, lw=2.5, label=f"Average precision {metrics['average_precision']:.3f}")
    axes[1].axhline(metrics["prevalence"], ls="--", color="#73737A", label="Prevalence baseline")
    axes[1].set(xlabel="Recall", ylabel="Precision", title="Minority outcome performance")
    for ax in axes:
        ax.set(xlim=(0,1), ylim=(0,1))
        ax.legend(loc="best", frameon=False)
        ax.grid(alpha=.15)
    fig.suptitle("30-day readmission | Patient-grouped test set", color=charcoal, fontsize=16, fontweight="bold")
    fig.savefig(out / "heldout_performance.png", dpi=160)
    plt.close(fig)

    cm = metrics["confusion_matrix"]
    fig, ax = plt.subplots(figsize=(7, 4.5), layout="constrained")
    labels = ["True negative", "False positive", "False negative", "True positive"]
    values = [cm[k] for k in ["tn", "fp", "fn", "tp"]]
    bars = ax.barh(labels, values, color=[charcoal, "#B88F9F", "#B88F9F", burgundy])
    ax.invert_yaxis()
    ax.bar_label(bars, labels=[f"{v:,}" for v in values], padding=5)
    ax.set_xlim(0, max(values)*1.22)
    ax.set_xlabel("Encounters")
    ax.set_title("Fixed 0.50 model-score threshold", fontweight="bold", color=charcoal)
    ax.grid(axis="x", alpha=.15)
    fig.suptitle("Classification outcomes on held-out patients", color=charcoal, fontsize=15)
    fig.savefig(out / "threshold_outcomes.png", dpi=160)
    plt.close(fig)

def run(data_path=None, output_dir=ROOT / "images"):
    data, sha256 = load_data(data_path)
    X, y, groups = prepare(data)
    model, train, test, score = fit_model(X, y, groups)
    metrics = evaluate(y.iloc[test], score)
    metrics.update({"raw_encounters":len(data), "eligible_encounters":len(X),
                    "train_encounters":len(train), "test_encounters":len(test),
                    "train_patients":int(groups.iloc[train].nunique()), "test_patients":int(groups.iloc[test].nunique()),
                    "train_prevalence":float(y.iloc[train].mean()), "patient_overlap":0,
                    "seed":SEED,"data_sha256":sha256, "scikit_learn":sklearn.__version__,
                    "features":FEATURES})
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    save_visuals(y.iloc[test], score, metrics, out)
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2)+"\n", encoding="utf-8")
    return metrics

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", help="Official UCI ZIP or diabetic_data.csv (default: download from UCI)")
    parser.add_argument("--output-dir", type=Path, default=ROOT/"images")
    args = parser.parse_args()
    print(json.dumps(run(args.data, args.output_dir), indent=2))
