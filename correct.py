"""Step 4: fix regular prices that the first parser got wrong, using rules on the raw data alone.

A product's regular price is not trusted when:

- multi_buy: it equals a multi-buy total ("2 for $7.50" saved as a regular price of $7.50),
- points_offer: it is a whole dollar amount of $20 or more on a product on sale
  ("Buy $30 and get 500 PTS" saved as a regular price of $30),
- over_60_off: the sale price is less than 40% of it, which usually means the price of
  another product on the same page was picked up.

The real regular price of these products is unknown, so the sale price is used for both and the
product is not counted as on sale.
"""
import pandas as pd

from transform import add_discounts

MAX_DISCOUNT = 0.6       # same limit as discount_over_60 in quality.py
POINTS_MINIMUM = 20.0


def wrong_price_reason(df):
    """Return the first rule each row breaks, or None when its prices look right."""
    on_sale = df["salePrice"] < df["price"]
    rules = {
        "multi_buy": (df["multiBuyQuantity"] > 1)
                     & ((df["price"] - df["multiBuyPrice"]).abs() < 0.005),
        "points_offer": on_sale
                        & (df["price"] >= POINTS_MINIMUM)
                        & ((df["price"] % 1).abs() < 0.005),
        "over_60_off": df["salePrice"] < (1 - MAX_DISCOUNT) * df["price"],
    }
    reason = pd.Series(None, index=df.index, dtype="object")
    for name, broken in rules.items():
        reason = reason.mask(reason.isna() & broken.fillna(False), name)
    return reason


def correct_prices(clean):
    """Return the products with untrusted regular prices replaced. raw_ columns keep the old values."""
    result = clean.rename(columns={
        "price": "raw_price",
        "salePrice": "raw_sale_price",
        "on_sale": "raw_on_sale",
        "discount_pct": "raw_discount_pct",
    })
    raw = result.rename(columns={"raw_price": "price", "raw_sale_price": "salePrice"})
    result["correction"] = wrong_price_reason(raw)
    result["was_corrected"] = result["correction"].notna()
    result["price"] = result["raw_price"].where(~result["was_corrected"], result["raw_sale_price"])
    result["salePrice"] = result["raw_sale_price"]
    return add_discounts(result)
