"""Step 2: count problems in the raw data, without changing it."""


def find_problems(df):
    """Return a dictionary of problem name -> number of rows."""
    return {
        "missing_price": int(df["price"].isna().sum()),
        "duplicate_url": int(df.duplicated(subset="sourceUrl").sum()),
        "sale_above_regular": int((df["salePrice"] > df["price"]).sum()),
        "discount_over_60": int((df["salePrice"] < 0.4 * df["price"]).sum()),
    }
