"""Extended descriptive analysis and fixed-model benchmarks for hospital readmission."""
from pathlib import Path
import argparse
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.pipeline import Pipeline
from sklearn.inspection import permutation_importance
from analysis import ROOT, load_data, prepare, fit_model, evaluate, EXCLUDED_DISPOSITIONS, SEED

def map_diag_code(code):
    """Broad ICD-9 groupings for descriptive comparison, not clinical coding."""
    if pd.isna(code) or str(code).strip() in {"", "?"}:
        return "Unknown"
    code = str(code).strip()
    if code.startswith(("V", "E")):
        return "Supplemental / external"
    try:
        value = float(code)
    except ValueError:
        return "Unknown"
    for lo, hi, label in [
        (1,139.99,"Infectious"), (140,239.99,"Neoplasms"),
        (240,279.99,"Endocrine / metabolic"), (280,289.99,"Blood disorders"),
        (290,319.99,"Mental disorders"), (320,389.99,"Nervous / sensory"),
        (390,459.99,"Circulatory"), (460,519.99,"Respiratory"),
        (520,579.99,"Digestive"), (580,629.99,"Genitourinary"),
        (630,679.99,"Pregnancy / childbirth"), (680,709.99,"Skin"),
        (710,739.99,"Musculoskeletal"), (740,759.99,"Congenital"),
        (760,779.99,"Perinatal"), (780,799.99,"Symptoms / signs"),
        (800,999.99,"Injury / poisoning")]:
        if lo <= value <= hi:
            return label
    return "Other"

def rate_table(df, group):
    return (df.groupby(group, observed=True)["early_readmission"].agg(encounters="size", readmitted="sum")
            .assign(rate=lambda t: t.readmitted/t.encounters).reset_index())

def descriptive_analysis(raw, out):
    cohort = raw.loc[~raw.discharge_disposition_id.isin(EXCLUDED_DISPOSITIONS)].copy()
    cohort["early_readmission"] = cohort.readmitted.eq("<30")
    cohort["medication_band"] = pd.cut(cohort.num_medications, bins=[-1,9,19,29,np.inf],
                                      labels=["0–9","10–19","20–29","30+"])
    for c in ("diag_1","diag_2","diag_3"):
        cohort[c+"_group"] = cohort[c].map(map_diag_code)
    tables = {group: rate_table(cohort,group) for group in
              ["age","medication_band","diag_1_group","diag_2_group","diag_3_group"]}
    # Save aggregate groups only; very small cells not displayed or published.
    tables = {k:v.loc[v.encounters>=50] for k,v in tables.items()}
    fig, axes = plt.subplots(2, 2, figsize=(14,9), layout="constrained")
    def plot_rate(table, group, ax, title):
        ax.barh(table[group].astype(str), table.rate*100, color="#70233D")
        ax.set(xlabel="Recorded <30-day readmission (%)", title=title)
        for idx, row in enumerate(table.itertuples()):
            ax.text(row.rate*100+.15, idx, f"n={row.encounters:,}", va="center", fontsize=8)
        ax.set_xlim(0, max(table.rate*100)*1.35)
        ax.grid(axis="x", alpha=.15)
    plot_rate(tables["age"],"age",axes[0,0],"By age band")
    plot_rate(tables["medication_band"],"medication_band",axes[0,1],"By medication count")
    plot_rate(tables["diag_1_group"].nlargest(8,"encounters"),"diag_1_group",axes[1,0],"Primary diagnosis — most frequent groups")
    plot_rate(tables["diag_2_group"].nlargest(8,"encounters"),"diag_2_group",axes[1,1],"Secondary diagnosis — most frequent groups")
    fig.suptitle("Historical encounter outcomes | descriptive, not causal",fontsize=16,fontweight="bold")
    fig.savefig(out/"cohort_patterns.png",dpi=160)
    plt.close(fig)
    fig,ax=plt.subplots(figsize=(10,5),layout="constrained")
    plot_rate(tables["diag_3_group"].nlargest(10,"encounters"),"diag_3_group",ax,"Third diagnosis — most frequent groups")
    fig.savefig(out/"third_diagnosis.png",dpi=160)
    plt.close(fig)
    (out/"cohort_patterns.json").write_text(json.dumps({k:v.to_dict("records") for k,v in tables.items()},indent=2,default=str)+"\n")
    return tables

def compare_models(X,y,groups,out):
    logistic,train,test,baseline_score = fit_model(X,y,groups)
    train_X,test_X=X.iloc[train],X.iloc[test]
    train_y,test_y=y.iloc[train],y.iloc[test]
    weights=np.where(train_y.eq(1),len(train_y)/(2*train_y.sum()),len(train_y)/(2*(len(train_y)-train_y.sum())))
    models={
        "Logistic regression": logistic,
        "Random forest": Pipeline([("prepare",clone(logistic.named_steps["prepare"])),
                                  ("model",RandomForestClassifier(n_estimators=80,max_depth=10,min_samples_leaf=25,class_weight="balanced",random_state=SEED,n_jobs=2))]),
        "Gradient boosting": Pipeline([("prepare",clone(logistic.named_steps["prepare"])),
                                      ("model",GradientBoostingClassifier(n_estimators=60,max_depth=2,random_state=SEED))])}
    scores={"Logistic regression": baseline_score}
    models["Random forest"].fit(train_X,train_y)
    models["Gradient boosting"].fit(train_X,train_y,model__sample_weight=weights)
    for name in ["Random forest","Gradient boosting"]:
        scores[name]=models[name].predict_proba(test_X)[:,1]
    metrics={name:evaluate(test_y,score) for name,score in scores.items()}
    (out/"model_comparison.json").write_text(json.dumps(metrics,indent=2)+"\n")
    fig,ax=plt.subplots(figsize=(9,4.5),layout="constrained")
    pd.DataFrame(metrics).T[["roc_auc","average_precision","balanced_accuracy_at_0_5"]].plot.bar(ax=ax,color=["#70233D","#465562","#B88F9F"])
    ax.set(title="Fixed model comparison | same grouped holdout",ylabel="Metric",xlabel="",ylim=(0,1))
    ax.tick_params(axis="x",rotation=0)
    ax.grid(axis="y",alpha=.15)
    fig.savefig(out/"model_comparison.png",dpi=160);plt.close(fig)
    # Test-set permutation importance by original feature, measured in AP;
    # descriptive post-fit diagnostic, not input to model selection.
    sample=test_X.sample(min(5000,len(test_X)),random_state=SEED)
    imp=permutation_importance(models["Random forest"],sample,test_y.loc[sample.index],
                              scoring="average_precision",n_repeats=3,random_state=SEED,n_jobs=1)
    importance=pd.DataFrame({"feature":sample.columns,"mean_ap_decrease":imp.importances_mean,
                             "std":imp.importances_std}).sort_values("mean_ap_decrease")
    fig,ax=plt.subplots(figsize=(9,6),layout="constrained")
    ax.barh(importance.feature,importance.mean_ap_decrease,xerr=importance["std"],color="#70233D",alpha=.85)
    ax.axvline(0,color="#24262B",lw=1)
    ax.set(title="Random forest | permutation importance",xlabel="Decrease in average precision when shuffled")
    fig.savefig(out/"feature_importance.png",dpi=160);plt.close(fig)
    importance.to_json(out/"feature_importance.json",orient="records",indent=2)
    return metrics,importance

def run(data_path=None,output=ROOT/"images"):
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
    raw,_=load_data(data_path)
    descriptive_analysis(raw,output)
    X,y,groups=prepare(raw)
    metrics,importance=compare_models(X,y,groups,output)
    print(json.dumps(metrics,indent=2))
    return metrics,importance

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data")
    parser.add_argument("--output",type=Path,default=ROOT/"images")
    args=parser.parse_args()
    run(args.data,args.output)
