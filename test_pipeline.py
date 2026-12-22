"""Checks quality.py, transform.py and correct.py on tiny tables with known answers.

    python -m unittest
"""
import unittest

import pandas as pd

from correct import correct_prices
from quality import find_problems
from transform import transform


def example():
    return pd.DataFrame(
        [
            ("Milk", 4.00, 3.00, "url-1"),       # on sale, 25% off
            ("Bread", 3.00, 3.00, "url-2"),      # not on sale
            ("Milk", 4.00, 3.00, "url-1"),       # duplicate
            ("Eggs", None, 2.00, "url-3"),       # no price
            ("Rice", 5.00, 6.00, "url-4"),       # sale price above regular
            ("Candy", 10.00, 2.00, "url-5"),     # 80% off: suspicious
            ("Tea", 3.00, 2.00, "url-6"),        # 33.3% off
        ],
        columns=["name", "price", "salePrice", "sourceUrl"],
    )


class QualityTest(unittest.TestCase):
    def test_counts_each_problem(self):
        expected = {
            "missing_price": 1,
            "duplicate_url": 1,
            "sale_above_regular": 1,
            "discount_over_60": 1,
        }
        self.assertEqual(find_problems(example()), expected)


class TransformTest(unittest.TestCase):
    def test_removes_bad_rows_and_duplicates(self):
        self.assertEqual(list(transform(example())["name"]), ["Milk", "Bread", "Candy", "Tea"])

    def test_marks_sales(self):
        self.assertEqual(list(transform(example())["on_sale"]), [True, False, True, True])

    def test_calculates_discount(self):
        self.assertEqual(list(transform(example())["discount_pct"]), [25.0, 0.0, 80.0, 33.3])

    def test_does_not_change_the_raw_data(self):
        raw = example()
        transform(raw)
        pd.testing.assert_frame_equal(raw, example())


def offers():
    return pd.DataFrame(
        [
            ("Milk", 4.00, 3.00, 1, 4.00, "url-1"),       # normal sale
            ("Chips", 7.50, 4.79, 2, 7.50, "url-2"),      # "2 for $7.50" saved as regular price
            ("Truffles", 30.00, 9.99, 1, 30.00, "url-3"), # "Buy $30, get points" saved as price
            ("Wraps", 28.99, 4.19, 1, 28.99, "url-4"),    # another product's price, 86% off
            ("Rice", 20.00, 20.00, 1, 20.00, "url-5"),    # whole dollars but not on sale
        ],
        columns=["name", "price", "salePrice", "multiBuyQuantity", "multiBuyPrice", "sourceUrl"],
    )


class CorrectTest(unittest.TestCase):
    def test_names_the_rule_each_wrong_price_breaks(self):
        result = correct_prices(transform(offers())).set_index("name")
        self.assertEqual(list(result["correction"].fillna("")),
                         ["", "multi_buy", "points_offer", "over_60_off", ""])
        self.assertEqual(list(result["was_corrected"]), [False, True, True, True, False])

    def test_untrusted_prices_are_not_counted_as_sales(self):
        result = correct_prices(transform(offers())).set_index("name")
        self.assertEqual(list(result["on_sale"]), [True, False, False, False, False])
        self.assertEqual(list(result["discount_pct"]), [25.0, 0.0, 0.0, 0.0, 0.0])
        self.assertEqual(result.loc["Wraps", "price"], 4.19)

    def test_keeps_the_raw_prices(self):
        result = correct_prices(transform(offers())).set_index("name")
        self.assertEqual(result.loc["Wraps", "raw_price"], 28.99)
        self.assertTrue(result.loc["Wraps", "raw_on_sale"])


if __name__ == "__main__":
    unittest.main()
