"""Generate the complete, readable Jupyter version from analysis.py.

The script is the canonical implementation. The notebook includes verbatim
function bodies rather than a thin import wrapper; regenerating it after a
script edit keeps both entry points consistent. No notebook dependencies
are needed to build the .ipynb file.
"""
from pathlib import Path
import ast
import json

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "analysis.py"
NOTEBOOK = ROOT / "Commodity_Cost_Intelligence.ipynb"


def markdown(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text.splitlines(keepends=True)}


def code(text):
    return {
        "cell_type": "code", "metadata": {}, "execution_count": None,
        "outputs": [], "source": text.splitlines(keepends=True)
    }


def build():
    source = SOURCE.read_text(encoding="utf-8")
    module = ast.parse(source)
    lines = source.splitlines(keepends=True)
    functions = {
        node.name: "".join(lines[node.lineno - 1:node.end_lineno])
        for node in module.body if isinstance(node, ast.FunctionDef)
    }
    first = next(node.lineno for node in module.body if isinstance(node, ast.FunctionDef))
    setup = "".join(lines[:first - 1]).replace(
        "ROOT=Path(__file__).resolve().parent",
        "ROOT=Path.cwd().resolve()"
    )
    steps = [
        ("inputs", "01 | Source inputs and validation",
         "Read the category/SKU map and published monthly observations. Verify positive PPI values, unique keys, expected source coverage and benchmark availability."),
        ("build_benchmark", "02 | Published index versus proxy extension",
         "Retain official gaps. Anchor the screen scenario extension to the last published January 2025 value and apply the broader doors/sash/trim index movements. Exclude the modeled tail from published-evidence metrics."),
        ("generate_transactions", "03 | Fictional invoice and price history",
         "Use deterministic random sampling and a backward effective-dated merge. Generate a deliberate product-mix shift independently of market observations so the fixed-item index controls for it."),
        ("analyze", "04 | Fixed-mix index, spend bridge and negotiation queue",
         "Keep the SKU/region grain. Calculate fixed-weight supplier indices, raw blended indices, the 2024–2025 price and volume/mix bridge, annualized quote exposure and matched-versus-proxy evidence. Assertions verify key uniqueness, bridge reconciliation and coverage."),
        ("charts", "05 | Visual diagnostics",
         "Generate the overview dashboard (incremental cost, quoted versus market reference, regional exposure, evidence quality) and seven category trend small multiples. The dashed series uses the transparent modeled extension."),
        ("report", "06 | Portable interactive negotiation lab",
         "Embed the two chart images and a category-level table in a standalone HTML file. The slider compares a counteroffer at a chosen demand-volume assumption to the modeled quoted increase; differences are not realized savings.")
    ]
    cells = [
        markdown("# Commodity & Cost Intelligence\n\n"
                 "HVAC and windows/door products | 2021–2025 historical case and 2026 modeled proposal.\n\n"
                 "This notebook contains the complete implementation, generated from analysis.py. "
                 "Start Jupyter in this project folder (where data/ is located) and run all cells. "
                 "The script remains the canonical command-line entry point; rerun build_notebook.py after edits. "
                 "Fictional commercial transactions are separate from public benchmark observations."),
        code(setup + "\nassert DATA.is_dir(), 'Start Jupyter in the project directory'\n"
             "from IPython.display import display, Image\n")
    ]
    for name, title, explanation in steps:
        cells.extend([markdown(f"## {title}\n\n{explanation}"), code(functions[name])])
    cells.extend([
        markdown("## 07 | Execute the workflow and export evidence\n\n"
                 "Regenerate the source invoice/contract CSVs, CSV analytical outputs, PNG charts, HTML report and metrics JSON from the frozen input files."),
        code(functions["main"] + "\n\nstats = main()\n"),
        markdown("## 08 | Review the reconciled results\n\n"
                 "Inspect source counts, the screen-data exception, quote detail at SKU/region grain, category prioritization, and the price/volume-mix bridge. "
                 "The generated interactive report can be opened locally in a browser."),
        code("""products, raw = inputs()
display(products, raw.groupby("series_id").size().rename("published_months"))
benchmark = pd.read_csv(OUT / "benchmark_with_status.csv")
display(benchmark.query("series_id == @SCREEN_ID").tail(14))
quote_detail = pd.read_csv(OUT / "quote_detail.csv")
display(quote_detail.head(12))
queue = pd.read_csv(OUT / "negotiation_queue.csv")
display(queue)
bridge = pd.read_csv(OUT / "spend_bridge.csv")
display(bridge.groupby("category")[["price_effect", "volume_mix_effect"]].sum())
print(json.dumps(stats, indent=2))
"""),
        code("""display(Image(filename=str(OUT / "portfolio_overview.png")))
display(Image(filename=str(OUT / "category_trends.png")))
print("Interactive report:", OUT / "negotiation_report.html")
"""),
        markdown("## 09 | Independent checks\n\n"
                 "From the project folder run `python -m unittest -v test_analysis.py` to validate source gaps, fixed-item price index, exposure, evidence handling and reconciliation. "
                 "For benchmark IDs, assumptions, and limits see START_HERE.md.")
    ])
    # Stable identifiers improve readability in modern Jupyter without requiring nbformat.
    for n, cell in enumerate(cells, start=1):
        cell["id"] = f"commodity-{n:02d}"
    notebook = {"cells": cells, "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "file_extension": ".py", "mimetype": "text/x-python"}
    }, "nbformat": 4, "nbformat_minor": 5}
    NOTEBOOK.write_text(json.dumps(notebook, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
