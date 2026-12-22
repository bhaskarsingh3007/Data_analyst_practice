# FreshCo Price Pipeline

**Question:** which FreshCo categories have the most and biggest discounts, and how reliable is the data?

**Answer:** Snacks & Candy had the largest share of products on sale (48.2%), followed by Cheese &
Deli (43.5%). Average discounts were close across most categories (about 21-25% off). The raw data
was not fully reliable: 18 of 1,590 products (1.1%) had a regular price that could not be trusted,
and these were not counted as on sale.

## Steps

1. `extract.py` reads the raw CSV
2. `quality.py` counts problems
3. `transform.py` removes duplicates and calculates discounts
4. `correct.py` flags regular prices that cannot be trusted, using rules on the raw data
5. `load.py` saves the products in SQLite
6. `queries.sql` and `charts.py` answer the question
7. `app.py` shows the results in a browser

## Run (Windows, Python 3)

    python -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python run_pipeline.py --sample
    .venv\Scripts\python -m unittest

Without `--sample` it runs on the full data, which is not shared here.

## Web app

After running the pipeline, start the app and open http://localhost:8000/ in a browser:

    .venv\Scripts\python app.py

Use `app.py --sample` after `run_pipeline.py --sample`, and `--port` to change the port. The
Overview page shows the discounts by category, with a switch between corrected and raw prices, and
the effect of the corrections. The Products page searches and filters every product and shows the
raw price, and the rule that flagged it, next to the corrected one. The app only reads
`output/prices.db` and needs nothing beyond Python's standard library. Press Ctrl+C to stop it.

## Data

Collected in late November 2026 from one FreshCo store's web pages with my own crawler: 1,648 rows.
Only a 40-row sample is included.

## Data quality

| Problem | Rows | What was done |
|---|---|---|
| Same product page listed twice, in two categories | 58 | Kept the first |
| Missing price | 0 | - |
| Sale price above regular price | 0 | - |
| Regular price that cannot be trusted | 18 | Not counted as on sale, see below |

`correct.py` does not trust a product's regular price when one of these rules matches:

| Rule | Rows | Example |
|---|---|---|
| **Multi-buy total:** the regular price equals a multi-buy offer's total | 7 | Ruffles chips at $4.79 with a "regular price" of $7.50, the price of 2 bags |
| **Over 60% off:** the sale price is less than 40% of the regular price | 10 | Tortillas at $4.19 with a "regular price" of $28.99; a bread on the same category pages has the same $28.99, so it most likely belongs to another product |
| **Points offer:** a whole-dollar regular price of $20 or more on a product on sale | 1 | Lindt truffles at $9.99 with a "regular price" of $30.00, matching "Buy $30 and get points" offers |

The real regular price of these products is unknown, so the sale price is used for both and they
are not counted as discounts. The raw prices are kept in `raw_` columns.

## Results

![Discounts by category](results/discounts.png)

- **Most products on sale:** Snacks & Candy (48.2%), Cheese & Deli (43.5%), Frozen (36.9%).
- **Biggest average discount:** Fresh Fruits & Vegetables (25.4%), but from only 23 products on sale.
- **Effect of the corrections:** products on sale fell from 519 to 501. Snacks & Candy changed most
  (104 to 96, all multi-buy chips and one points offer), but no category changed place in the top three.

The full tables are in [`results/`](results/).

## Limitations

- One store and one short period, so this says nothing about price trends or other stores.
- The crawler collected up to about 200 products per category, not everything the store sells.
- A product listed in two categories is counted only in the first.
- The rules only catch prices that look clearly wrong. A wrong regular price that looks like a
  normal discount (for example 20-40% off) is not caught, so some discounts may still be wrong.
- Some flagged products may really have been on sale (berries at $1.77 instead of $4.99 could be a
  real clearance). The 60% and $20 limits are judgment calls.
- Multi-buy offers ("2 for $7.50") are not counted as discounts.
- Some categories have few products on sale (Seafood 10, Pantry 15), so their averages are uncertain.
