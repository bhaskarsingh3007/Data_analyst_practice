"""Step 3: clean the data and calculate discounts."""


def add_discounts(df):
    """Return a copy with on_sale and discount_pct (0 when there is no sale)."""
    result = df.copy()
    result["on_sale"] = result["salePrice"] < result["price"]
    saving = result["price"] - result["salePrice"]
    result["discount_pct"] = (saving / result["price"] * 100).round(1)
    return result


def transform(df):
    """Drop unusable rows, keep one row per product page, and add discounts."""
    clean = df.dropna(subset=["price"])
    clean = clean[clean["salePrice"] <= clean["price"]]
    clean = clean.drop_duplicates(subset="sourceUrl", keep="first")
    return add_discounts(clean)
