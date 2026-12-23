"""Copy the Complete Journey tables from the completejourney-py package to data/raw.

The package already ships Parquet, so the files are copied unchanged and all
cleaning happens in dbt. data/ is gitignored: never publish the raw data.
"""
import shutil
from importlib import resources
from pathlib import Path

import pyarrow.parquet as pq

EXPECTED_ROWS = {
    "campaign_descriptions": 27,
    "campaigns": 6_589,
    "coupon_redemptions": 2_102,
    "coupons": 116_204,
    "demographics": 801,
    "products": 92_331,
    "promotions": 20_940_529,
    "transactions": 1_469_307,
}
RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    source = resources.files("completejourney_py") / "data"
    for table, expected in EXPECTED_ROWS.items():
        target = RAW / f"{table}.parquet"
        with resources.as_file(source / f"{table}.parquet") as path:
            shutil.copyfile(path, target)
        rows = pq.read_metadata(target).num_rows
        if rows != expected:
            raise SystemExit(f"{table}: expected {expected:,} rows, got {rows:,}")
        print(f"{table:<22}{rows:>12,} rows")


if __name__ == "__main__":
    main()
