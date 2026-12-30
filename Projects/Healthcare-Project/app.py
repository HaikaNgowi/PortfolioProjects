"""Optional read-only dashboard for the aggregate analysis results."""
import json
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="Readmission analysis", layout="wide")
st.title("Hospital readmission | Model evaluation")
st.caption("Historical UCI dataset · Patient-grouped holdout · Educational analysis, not clinical decision support")
metrics_path = ROOT / "images" / "metrics.json"
if not metrics_path.exists():
    st.info("Run python analysis.py from the project folder to generate aggregate results.")
    st.stop()
m = json.loads(metrics_path.read_text())
a,b,c,d = st.columns(4)
a.metric("Test encounters", f"{m['test_encounters']:,}")
b.metric("30-day prevalence", f"{m['prevalence']:.1%}")
c.metric("ROC AUC", f"{m['roc_auc']:.3f}")
d.metric("Average precision", f"{m['average_precision']:.3f}")
st.image(str(ROOT / "images" / "heldout_performance.png"))
st.image(str(ROOT / "images" / "threshold_outcomes.png"))
st.caption("The 0.50 score threshold is illustrative; class weighting means these scores are not calibrated probabilities.")
