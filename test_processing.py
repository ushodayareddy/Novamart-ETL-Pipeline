"""Independent targeted checks of the unmodified shared processing functions."""
import os
import tempfile
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
from pipeline import extract_data, validate_data, transform_data


def test_batch(batch, out, expected_valid, expected_rejected):
    out.mkdir()
    masters, raw = extract_data(batch, out)
    count = len(raw)
    good, bad = validate_data(raw, masters, out)
    good = transform_data(good, masters, out)
    assert len(good) == expected_valid and len(bad) == expected_rejected
    assert count == len(good) + len(bad)
    assert good.order_id.is_unique
    assert len(pd.read_csv(out / "processed.csv")) == len(good)
    assert (good.net_sales == (good.gross_amount - good.discount).round(2)).all()
    print(f"PASS: {batch}: {count} source, {len(good)} valid, {len(bad)} rejected")
    return masters, good, bad


def main():
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp)
        masters, good, bad = test_batch("sales_orders", base / "normal", 33, 7)
        assert all(len(frame) == 40 for frame in masters.values())
        q = pd.read_csv(base / "normal" / "quality.csv").iloc[0]
        assert q.duplicates == 1 and q.missing == 1 and q.valid_pct == 82.5
        assert round(good.gross_amount.sum(), 2) == 5974.00
        assert round(good.net_sales.sum(), 2) == 5809.00
        reasons = "|".join(bad.rejection_reason)
        for reason in ["quantity", "date", "unknown product_id", "duplicate",
                       "discount", "missing", "inactive"]:
            assert reason in reasons
        print("PASS: baseline quality metrics, rejection reasons and sales totals")
        test_batch("batch2", base / "batch2", 39, 1)
        test_batch("clean", base / "clean", 39, 0)
        missing_out = base / "missing"
        missing_out.mkdir()
        try:
            extract_data("missing", missing_out)
        except ValueError as exc:
            assert "discount" in str(exc)
            print("PASS: missing required discount column is detected")
        else:
            raise AssertionError("Missing-column fixture was accepted")

        # Extra boundary cases in memory; shared CSVs are not modified.
        extra = base / "extra"
        extra.mkdir()
        data = good.drop(columns=["gross_amount", "net_sales"]).iloc[:1]
        cases = [
            ("store_id", "999999", "unknown store_id"),
            ("customer_id", "999999", "unknown customer_id"),
            ("product_id", "999999", "unknown product_id"),
            ("quantity", "1.5", "quantity"),
            ("quantity", "0", "quantity"),
            ("unit_price", "0", "price"),
            ("discount", "-1", "discount"),
            ("order_date", "2026-02-30", "date"),
        ]
        for col, val, expected in cases:
            row = data.copy().astype(str)
            row.loc[row.index[0], col] = val
            accepted, rejected = validate_data(row, masters, extra)
            assert len(accepted) == 0 and len(rejected) == 1
            assert expected in rejected.rejection_reason.iloc[0]
            print(f"PASS: {col}={val} -> {expected}")
    print("\nALL PYTHON PROCESSING TESTS PASSED (no MySQL operations).")


if __name__ == "__main__":
    main()
