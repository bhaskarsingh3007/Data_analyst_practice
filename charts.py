"""Step 6: the chart that answers the main question."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def discount_chart(products, path):
    share = products.groupby("category")["on_sale"].mean().mul(100).sort_values()
    sales = products[products["on_sale"]].groupby("category")["discount_pct"]
    average = sales.mean().reindex(share.index)
    counts = sales.count().reindex(share.index, fill_value=0)

    figure, (left, right) = plt.subplots(1, 2, figsize=(11, 5), sharey=True)
    bars = left.barh(share.index, share.values, color="#2a6f97")
    left.bar_label(bars, fmt="%.0f%%", padding=3)
    left.set_title("Products on sale (%)")
    left.set_xlim(0, share.max() * 1.15 + 1)

    bars = right.barh(share.index, average.fillna(0).values, color="#d98032")
    labels = [f"{a:.0f}% (n={n})" if n else "none" for a, n in zip(average, counts)]
    right.bar_label(bars, labels=labels, padding=3)
    right.set_title("Average discount of those on sale (%)")
    right.set_xlim(0, average.max() * 1.3 + 1)

    figure.suptitle("FreshCo discounts by category, one store, late November 2026")
    figure.tight_layout()
    figure.savefig(path, dpi=150)
    plt.close(figure)
