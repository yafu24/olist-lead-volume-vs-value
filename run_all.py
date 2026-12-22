"""Rebuild the whole project from the raw CSVs in one command.

    python run_all.py           # everything (Excel formula verification takes ~8 minutes)
    python run_all.py --fast    # skip the slow Excel formula verification

Each step is a plain script in src/ and can also be run on its own.
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
PY = sys.executable

STEPS = [
    ("Download data if missing", [PY, "get_data.py"], SRC, lambda: not (ROOT / "data/raw/olist_closed_deals_dataset.csv").exists()),
    ("Profile raw data -> docs/data_profile.md", [PY, "profile_data.py"], SRC, None),
    ("Build DuckDB warehouse (staging + marts)", [PY, "build_warehouse.py"], SRC, None),
    ("Run analysis SQL -> results/*.csv", [PY, "run_analysis.py"], SRC, None),
    ("Statistical checks (Wilson, chi-square, bootstrap)", [PY, "stats_checks.py"], SRC, None),
    ("Budget scenario model (ASSUMED costs)", [PY, "scenario_model.py"], SRC, None),
    ("Collect headline numbers -> results/metrics.json", [PY, "build_metrics.py"], SRC, None),
    ("Charts -> images/", [PY, "charts.py"], SRC, None),
    ("Power BI model CSVs -> powerbi/model/", [PY, "export_powerbi.py"], SRC, None),
    ("Excel workbook -> excel/", [PY, "build_excel.py"], SRC, None),
    ("Render write-ups from templates/", [PY, "render_docs.py"], SRC, None),
    ("Data-quality tests (pytest)", [PY, "-m", "pytest", "-q"], ROOT, None),
    ("Build + execute notebook", [PY, "make_notebook.py"], SRC, None),
    ("", [PY, "-m", "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace", "analysis.ipynb"], ROOT / "notebooks", None),
    ("Verify Excel formulas against SQL (slow)", [PY, "verify_excel.py"], SRC, "slow"),
    ("Check every number in the write-ups", [PY, "check_numbers.py"], SRC, None),
]


def main() -> None:
    fast = "--fast" in sys.argv
    t0 = time.time()
    for name, cmd, cwd, cond in STEPS:
        if cond == "slow" and fast:
            print(f"-- skipped: {name}")
            continue
        if callable(cond) and not cond():
            continue
        if name:
            print(f"\n== {name}")
        subprocess.run(cmd, cwd=cwd, check=True, env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
    print(f"\nDone in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
