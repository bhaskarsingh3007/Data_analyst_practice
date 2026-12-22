"""Step 1: read the raw CSV."""
from pathlib import Path

import pandas as pd

COLUMNS = ["name", "brand", "category", "price", "salePrice", "multiBuyQuantity", "multiBuyPrice",
           "sourceUrl", "collectedAt"]


def extract(path):
    if not Path(path).exists():
        raise SystemExit(f"File not found: {path}")
    return pd.read_csv(path, usecols=COLUMNS)[COLUMNS]
