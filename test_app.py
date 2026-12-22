"""Checks app.py on a tiny database with known answers.

    python -m unittest test_app
"""
import sqlite3
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from contextlib import closing
from http.server import ThreadingHTTPServer
from pathlib import Path

import app

COLUMNS = ("name, brand, category, raw_price, raw_sale_price, raw_on_sale, raw_discount_pct, "
           "price, salePrice, on_sale, discount_pct, was_corrected, correction, sourceUrl")
PRODUCTS = [
    # Milk: on sale, right price.
    ("Milk", "A", "Dairy", 4.0, 3.0, 1, 25.0, 4.0, 3.0, 1, 25.0, 0, None, "https://example.com/milk"),
    # Cheese: the raw price was wrong, so it only looked on sale.
    ("Cheese", "B", "Dairy", 10.0, 2.0, 1, 80.0, 2.0, 2.0, 0, 0.0, 1, "over_60_off",
     "https://example.com/cheese"),
    ("Bread", "C", "Bakery", 3.0, 3.0, 0, 0.0, 3.0, 3.0, 0, 0.0, 0, None, "https://example.com/bread"),
    ("Bun <b>", "D", "Bakery", 2.0, 1.0, 1, 50.0, 2.0, 1.0, 1, 50.0, 0, None, "javascript:alert(1)"),
]


def make_database(path):
    with closing(sqlite3.connect(path)) as connection:
        connection.execute(f"CREATE TABLE products ({COLUMNS})")
        connection.executemany(f"INSERT INTO products VALUES ({', '.join('?' * 14)})", PRODUCTS)
        connection.commit()


class AppTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.db = Path(self.folder.name) / "prices.db"
        make_database(self.db)
        self.connection = app.connect(self.db)

    def tearDown(self):
        self.connection.close()
        self.folder.cleanup()

    def test_summary_uses_corrected_prices(self):
        summary = {row["category"]: row for row in app.category_summary(self.connection)}
        self.assertEqual(summary["Dairy"]["on_sale"], 1)
        self.assertEqual(summary["Dairy"]["pct_on_sale"], 50.0)
        self.assertEqual(summary["Dairy"]["avg_discount"], 25.0)

    def test_summary_can_use_raw_prices(self):
        summary = {row["category"]: row for row in app.category_summary(self.connection, "raw")}
        self.assertEqual(summary["Dairy"]["on_sale"], 2)
        self.assertEqual(summary["Dairy"]["avg_discount"], 52.5)

    def test_totals(self):
        total = app.totals(self.connection)
        self.assertEqual((total["products"], total["on_sale"], total["corrected"]), (4, 2, 1))
        self.assertEqual(total["pct_on_sale"], 50.0)

    def test_find_products_filters_and_sorts(self):
        rows, count = app.find_products(self.connection, category="Dairy")
        self.assertEqual([row["name"] for row in rows], ["Milk", "Cheese"])
        self.assertEqual(count, 2)
        rows, _ = app.find_products(self.connection, corrected=True)
        self.assertEqual([row["name"] for row in rows], ["Cheese"])
        rows, _ = app.find_products(self.connection, text="br")
        self.assertEqual([row["name"] for row in rows], ["Bread"])

    def test_find_products_limit_keeps_the_full_count(self):
        rows, count = app.find_products(self.connection, limit=1)
        self.assertEqual((len(rows), count), (1, 4))

    def test_pages_escape_data_and_skip_unsafe_links(self):
        status, body = app.handle("/products", {}, self.db)
        self.assertEqual(status, 200)
        self.assertIn("Bun &lt;b&gt;", body)
        self.assertNotIn("javascript:", body)
        self.assertIn("over 60% off", body)

    def test_overview_and_unknown_pages(self):
        self.assertEqual(app.handle("/", {"prices": ["raw"]}, self.db)[0], 200)
        self.assertEqual(app.handle("/nope", {}, self.db)[0], 404)

    def test_missing_database(self):
        status, body = app.handle("/", {}, Path(self.folder.name) / "missing.db")
        self.assertEqual(status, 503)
        self.assertIn("run_pipeline.py", body)

    def test_server_answers_on_localhost(self):
        app.Handler.db_path = self.db
        server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_address[1]}"
        try:
            with urllib.request.urlopen(base + "/") as response:
                self.assertIn("FreshCo discounts by category", response.read().decode("utf-8"))
            with self.assertRaises(urllib.error.HTTPError):
                urllib.request.urlopen(base + "/nope")
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
