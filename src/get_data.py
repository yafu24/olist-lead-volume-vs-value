"""Download the two public Olist datasets from Kaggle into data/raw/.

Uses kagglehub (no Kaggle API key is needed for these public datasets).
Run once: python src/get_data.py
"""
import shutil
from pathlib import Path

import kagglehub

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
DATASETS = ["olistbr/marketing-funnel-olist", "olistbr/brazilian-ecommerce"]


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for ds in DATASETS:
        src = Path(kagglehub.dataset_download(ds))
        for csv in src.rglob("*.csv"):
            shutil.copy2(csv, RAW / csv.name)
            print(f"copied {csv.name}")


if __name__ == "__main__":
    main()
