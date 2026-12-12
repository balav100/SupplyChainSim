"""Aggregate selected public retail SKUs into daily demand histories."""
import argparse
import io
from pathlib import Path
import zipfile
from urllib.request import urlopen

import pandas as pd

URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
CODES = ["85123A", "22423", "85099B"]

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    content = args.archive.read_bytes() if args.archive else urlopen(URL, timeout=90).read()
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        orders = pd.read_excel(
            io.BytesIO(archive.read("Online Retail.xlsx")), usecols=["InvoiceNo", "StockCode", "Quantity", "InvoiceDate"],
            engine="openpyxl",
        )
    orders["StockCode"] = orders["StockCode"].astype(str).str.strip()
    valid = orders.loc[
        (~orders["InvoiceNo"].astype(str).str.startswith("C")) & orders["StockCode"].isin(CODES) & orders["Quantity"].gt(0)
    ].copy()
    valid["date"] = valid["InvoiceDate"].dt.normalize()
    daily = valid.pivot_table(index="date", columns="StockCode", values="Quantity", aggfunc="sum", fill_value=0)
    if set(CODES) - set(daily.columns):
        raise ValueError("A selected stock code is missing from the source workbook.")
    days = pd.date_range("2011-06-01", "2011-11-30", freq="D", name="date")
    output = Path(__file__).resolve().parents[1] / "supply" / "data" / "demand.csv"
    daily.reindex(days, fill_value=0).reindex(columns=CODES).to_csv(output)
