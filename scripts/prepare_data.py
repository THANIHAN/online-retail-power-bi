"""Download the UCI "Online Retail II" workbook and save it as one Parquet file.

This script only changes the file format. It does not clean, filter or
de-duplicate anything: every cleaning rule lives in Power Query, so it can be
reviewed inside the Power BI model.

Why bother converting? The source is a 45 MB Excel workbook with the two years
on separate sheets. Parquet is far smaller and loads in seconds.

Usage (from the repository root):
    pip install -r scripts/requirements.txt
    python scripts/prepare_data.py
"""

import io
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

SOURCE_URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
OUTPUT = Path(__file__).resolve().parents[1] / "data" / "online_retail_ii_raw.parquet"
TEXT_COLUMNS = {"Invoice": str, "StockCode": str, "Description": str}


def main() -> None:
    print(f"Downloading {SOURCE_URL}")
    with urllib.request.urlopen(SOURCE_URL) as response:
        archive = zipfile.ZipFile(io.BytesIO(response.read()))

    workbook = io.BytesIO(archive.read("online_retail_II.xlsx"))
    sheets = pd.read_excel(
        workbook, sheet_name=None, dtype=TEXT_COLUMNS, engine="calamine"
    )

    # Keep the sheet name: Power Query needs it to remove the overlapping days.
    raw = pd.concat(
        [frame.assign(SourceSheet=name) for name, frame in sheets.items()],
        ignore_index=True,
    )
    raw = raw.rename(columns={"Customer ID": "CustomerID"})
    raw["CustomerID"] = raw["CustomerID"].astype("Int64")

    OUTPUT.parent.mkdir(exist_ok=True)
    raw.to_parquet(OUTPUT, index=False, compression="snappy")
    print(f"Wrote {len(raw):,} rows to {OUTPUT.name} ({OUTPUT.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
