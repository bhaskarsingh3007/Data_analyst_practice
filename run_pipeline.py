"""Runs every step in order.

    python run_pipeline.py            full data (needs data/freshco_raw.csv, not on GitHub)
    python run_pipeline.py --sample   small shared sample
"""
import sys
from pathlib import Path

from charts import discount_chart
from correct import correct_prices
from extract import extract
from load import load, read_queries, run_query
from quality import find_problems
from transform import transform

DATA = Path("data")


def main():
    sample = "--sample" in sys.argv[1:]
    output = Path("output/sample" if sample else "output")
    output.mkdir(parents=True, exist_ok=True)

    source = DATA / ("sample.csv" if sample else "freshco_raw.csv")
    raw = extract(source)
    print(f"1. Extract: {len(raw)} rows from {source}")

    print("2. Quality check:")
    for problem, count in find_problems(raw).items():
        print(f"   {problem}: {count}")

    clean = transform(raw)
    print(f"3. Transform: {len(clean)} rows kept, {len(raw) - len(clean)} removed")

    products = correct_prices(clean)
    print(f"4. Correct: {products['was_corrected'].sum()} products had an untrusted regular price")
    for rule, count in products["correction"].value_counts().items():
        print(f"   {rule}: {count}")

    database = output / "prices.db"
    load(products, database)
    print(f"5. Load: saved to {database}")

    print("6. Analysis:")
    for name, sql in read_queries("queries.sql").items():
        result = run_query(sql, database)
        result.to_csv(output / f"{name}.csv", index=False)
        print(f"\n   {name}\n{result.to_string(index=False)}")
    discount_chart(products, output / "discounts.png")
    print(f"\nTables and chart saved in {output}")


if __name__ == "__main__":
    main()
