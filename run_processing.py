"""Run the shared NovaMart extraction, validation and transformation only.

Run from the extracted Day04_NovaMart folder. No database connection or load
occurs: this runner calls the three existing functions in pipeline.py.
"""
import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
from pipeline import extract_data, validate_data, transform_data


def run_processing(batch, out):
    out.mkdir(parents=True, exist_ok=False)
    masters, raw = extract_data(batch, out)
    print("SOURCE PROFILING")
    for name, frame in [*masters.items(), (batch, raw)]:
        print(f"\n{name}.csv: {len(frame)} rows")
        print("Columns:", ", ".join(frame.columns))
        print("Data types:\n" + frame.dtypes.to_string())
        print("Null counts:\n" + frame.isna().sum().to_string())
        print("Exact duplicate rows:", int(frame.duplicated().sum()))
        print("Sample records:\n" + frame.head(2).to_string(index=False))
    source_count = len(raw)
    valid, rejected = validate_data(raw, masters, out)
    sales = transform_data(valid, masters, out)
    processed = pd.read_csv(out / "processed.csv")
    assert source_count == len(sales) + len(rejected), "Row counts do not reconcile"
    assert len(processed) == len(sales), "Master join changed valid row count"
    assert sales.order_id.is_unique, "Duplicate valid order IDs"
    assert (sales.quantity > 0).all() and (sales.net_sales >= 0).all()
    print("\nREJECTED RECORDS")
    print(rejected[["order_id", "rejection_reason"]].to_string(index=False))
    print("\nQUALITY SCORECARD (sales rows only)")
    print(pd.read_csv(out / "quality.csv").to_string(index=False))
    print(f"Gross amount: {sales.gross_amount.sum():,.2f}")
    print(f"Net sales:    {sales.net_sales.sum():,.2f}")
    print("\nTRANSFORMATION SAMPLE")
    print(processed[["order_id", "quantity", "unit_price", "discount",
                     "gross_amount", "net_sales", "customer_name",
                     "product_name", "store_name"]].head(5).to_string(index=False))
    print("\nPASS: Source counts reconcile, valid IDs are unique, joins preserve rows.")
    print("Output folder:", out.relative_to(ROOT) if out.is_relative_to(ROOT) else out)
    return sales, rejected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", default="sales_orders",
                        choices=["sales_orders", "batch2", "clean", "missing"])
    args = parser.parse_args()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    out = ROOT / "python_outputs" / args.batch / stamp
    try:
        run_processing(args.batch, out)
    except Exception as exc:
        print(f"CONTROLLED FAILURE: {exc}", file=sys.stderr)
        print(f"Check partial profiling evidence in: {out}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
