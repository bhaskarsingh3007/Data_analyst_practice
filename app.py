"""A small web app for exploring the pipeline's results in a browser.

    python run_pipeline.py      first, to create output/prices.db
    python app.py               then open http://localhost:8000/

    python app.py --sample      uses output/sample/prices.db (from run_pipeline.py --sample)
    python app.py --port 8080   uses another port

Only Python's standard library is used, so nothing extra needs installing.
"""
import argparse
import html
import sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

# Which columns hold each version of the prices (see correct.py).
PRICES = {
    "corrected": {"on_sale": "on_sale", "discount": "discount_pct", "title": "Corrected prices"},
    "raw": {"on_sale": "raw_on_sale", "discount": "raw_discount_pct", "title": "Raw prices (first parser)"},
}
# The rules in correct.py, in words.
RULE_NAMES = {
    "multi_buy": "multi-buy total",
    "points_offer": "points offer",
    "over_60_off": "over 60% off",
}
SORTS = {
    "discount": "discount_pct DESC, name",
    "price": "price, name",
    "name": "name",
}
PRODUCT_LIMIT = 200


# ---------- Data ----------

def connect(db_path):
    """Open the database read-only, so the app can never change it."""
    connection = sqlite3.connect(Path(db_path).resolve().as_uri() + "?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    return connection


def query(connection, sql, params=()):
    return [dict(row) for row in connection.execute(sql, params)]


def totals(connection, prices="corrected"):
    on_sale = PRICES[prices]["on_sale"]
    return query(connection, f"""
        SELECT COUNT(*) AS products,
               SUM({on_sale}) AS on_sale,
               ROUND(100.0 * AVG({on_sale}), 1) AS pct_on_sale,
               SUM(was_corrected) AS corrected,
               ROUND(100.0 * AVG(was_corrected), 1) AS pct_corrected
        FROM products""")[0]


def category_summary(connection, prices="corrected"):
    """Products, products on sale and average discount per category."""
    columns = PRICES[prices]
    return query(connection, f"""
        SELECT category,
               COUNT(*) AS products,
               SUM({columns['on_sale']}) AS on_sale,
               ROUND(100.0 * AVG({columns['on_sale']}), 1) AS pct_on_sale,
               ROUND(AVG(CASE WHEN {columns['on_sale']} = 1 THEN {columns['discount']} END), 1)
                   AS avg_discount
        FROM products
        GROUP BY category
        ORDER BY pct_on_sale DESC, category""")


def corrections(connection):
    """How the wrong prices changed each category (same as effect_of_corrections in queries.sql)."""
    return query(connection, """
        SELECT category,
               SUM(was_corrected) AS corrected,
               SUM(raw_on_sale) AS raw_on_sale,
               SUM(on_sale) AS on_sale,
               ROUND(AVG(CASE WHEN raw_on_sale = 1 THEN raw_discount_pct END), 1) AS raw_avg_discount,
               ROUND(AVG(CASE WHEN on_sale = 1 THEN discount_pct END), 1) AS avg_discount
        FROM products
        GROUP BY category
        ORDER BY corrected DESC, category""")


def categories(connection):
    return [row["category"] for row in query(
        connection, "SELECT DISTINCT category FROM products ORDER BY category")]


def find_products(connection, text="", category="", on_sale=False, corrected=False,
                  sort="discount", limit=PRODUCT_LIMIT):
    """Return (matching products, up to limit, and how many matched in all)."""
    where, params = [], []
    if text:
        where.append("name LIKE ?")
        params.append(f"%{text}%")
    if category:
        where.append("category = ?")
        params.append(category)
    if on_sale:
        where.append("on_sale = 1")
    if corrected:
        where.append("was_corrected = 1")
    condition = f" WHERE {' AND '.join(where)}" if where else ""

    count = connection.execute(f"SELECT COUNT(*) FROM products{condition}", params).fetchone()[0]
    rows = query(connection, f"""
        SELECT name, brand, category, raw_price, raw_sale_price, price, salePrice,
               discount_pct, on_sale, was_corrected, correction, sourceUrl
        FROM products{condition}
        ORDER BY {SORTS.get(sort, SORTS['discount'])}
        LIMIT ?""", [*params, limit])
    return rows, count


# ---------- Pages ----------

def esc(value):
    return html.escape("" if value is None else str(value))


def pct(value):
    return "-" if value is None else f"{value:.1f}%"


def money(value):
    return "" if value is None else f"${value:.2f}"


def products_link(**params):
    return "/products?" + urlencode({key: value for key, value in params.items() if value})


def bars(rows, field, label):
    """A horizontal bar chart drawn with plain HTML, longest bar first."""
    rows = sorted(rows, key=lambda row: row[field] or 0, reverse=True)
    top = max((row[field] or 0 for row in rows), default=0) or 1
    items = "".join(
        f'<a class="bar-row" href="{esc(products_link(category=row["category"]))}">'
        f'<span class="bar-label">{esc(row["category"])}</span>'
        f'<span class="bar-track"><span class="bar" style="width:{100 * (row[field] or 0) / top:.1f}%">'
        f'</span></span><span class="bar-value">{esc(label(row))}</span></a>'
        for row in rows
    )
    return f'<div class="bars">{items}</div>'


def page(title, body, active):
    nav = "".join(
        f'<a href="{href}"{" class=active" if name == active else ""}>{name}</a>'
        for name, href in [("Overview", "/"), ("Products", "/products")]
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} - FreshCo price pipeline</title>
<style>{STYLE}</style>
</head>
<body>
<header class="top"><strong>FreshCo price pipeline</strong><nav>{nav}</nav></header>
<main>{body}</main>
</body>
</html>"""


def overview_page(connection, prices):
    if prices not in PRICES:
        prices = "corrected"
    summary = category_summary(connection, prices)
    total = totals(connection, prices)
    leader = summary[0] if summary else None

    switch = "".join(
        f'<a href="/?prices={key}"{" class=active" if key == prices else ""}>{esc(value["title"])}</a>'
        for key, value in PRICES.items()
    )
    lede = ""
    if leader:
        lede = (f'<p class="lede"><b>{esc(leader["category"])}</b> has the largest share of products '
                f'on sale ({pct(leader["pct_on_sale"])}) with {PRICES[prices]["title"].lower()}.</p>')

    correction_rows = "".join(
        f'<tr><td><a href="{esc(products_link(category=row["category"], corrected="1"))}">'
        f'{esc(row["category"])}</a></td><td>{row["corrected"]}</td>'
        f'<td>{row["raw_on_sale"]}</td><td>{row["on_sale"]}</td>'
        f'<td>{pct(row["raw_avg_discount"])}</td><td>{pct(row["avg_discount"])}</td></tr>'
        for row in corrections(connection)
    )

    body = f"""
<h1>FreshCo discounts by category</h1>
<p class="muted">One FreshCo store, prices collected in late November 2026.</p>
<div class="switch">{switch}</div>
{lede}
<section class="cards">
  <div class="card"><div class="label">Products</div><div class="big">{total['products']:,}</div>
    <div class="muted">one row per product page</div></div>
  <div class="card"><div class="label">On sale</div><div class="big">{total['on_sale'] or 0:,}</div>
    <div class="muted">{pct(total['pct_on_sale'])} of products</div></div>
  <div class="card"><div class="label">Prices corrected</div><div class="big">{total['corrected'] or 0:,}</div>
    <div class="muted">{pct(total['pct_corrected'])} had an untrusted regular price</div></div>
</section>
<section class="grid">
  <div class="card"><h2>Share of products on sale</h2>
    <p class="muted">Sale price below the regular price, % of the category.</p>
    {bars(summary, "pct_on_sale", lambda row: f"{pct(row['pct_on_sale'])} ({row['on_sale']} of {row['products']})")}
  </div>
  <div class="card"><h2>Average discount of products on sale</h2>
    <p class="muted">Mean % off; n is the number on sale. A small n means an uncertain average.</p>
    {bars(summary, "avg_discount", lambda row: f"{pct(row['avg_discount'])} (n={row['on_sale']})")}
  </div>
</section>
<section class="card">
  <h2>Effect of the price corrections</h2>
  <p class="muted">Click a category to see its corrected products.</p>
  <div class="scroll"><table>
    <thead><tr><th>Category</th><th>Prices corrected</th><th>On sale, raw</th>
      <th>On sale, corrected</th><th>Avg discount, raw</th><th>Avg discount, corrected</th></tr></thead>
    <tbody>{correction_rows}</tbody>
  </table></div>
</section>"""
    return page("Overview", body, "Overview")


def first(params, key):
    return params.get(key, [""])[0].strip()


def products_page(connection, params):
    text, category, sort = first(params, "q"), first(params, "category"), first(params, "sort")
    on_sale, corrected = first(params, "sale") == "1", first(params, "corrected") == "1"
    sort = sort if sort in SORTS else "discount"
    rows, count = find_products(connection, text, category, on_sale, corrected, sort)

    options = '<option value="">All categories</option>' + "".join(
        f'<option{" selected" if name == category else ""}>{esc(name)}</option>'
        for name in categories(connection)
    )
    sort_options = "".join(
        f'<option value="{key}"{" selected" if key == sort else ""}>{label}</option>'
        for key, label in [("discount", "Biggest discount"), ("price", "Lowest price"), ("name", "Name")]
    )

    def name_cell(row):
        name = esc(row["name"])
        url = row["sourceUrl"] or ""
        return f'<a href="{esc(url)}" target="_blank" rel="noopener">{name}</a>' if url.startswith("https://") else name

    def raw_cell(row):
        if not row["was_corrected"]:
            return '<span class="muted">same</span>'
        reason = RULE_NAMES.get(row["correction"], row["correction"])
        return (f'{money(row["raw_price"])} / {money(row["raw_sale_price"])}'
                f'<div class="muted">{esc(reason)}</div>')

    table_rows = "".join(
        f'<tr><td>{name_cell(row)}<div class="muted">{esc(row["brand"])}</div></td>'
        f'<td>{esc(row["category"])}</td><td>{money(row["price"])}</td>'
        f'<td>{money(row["salePrice"]) if row["on_sale"] else ""}</td>'
        f'<td>{pct(row["discount_pct"]) if row["on_sale"] else ""}</td>'
        f'<td>{raw_cell(row)}</td></tr>'
        for row in rows
    ) or '<tr><td colspan="6" class="muted">No products match.</td></tr>'

    shown = f"Showing {len(rows):,} of {count:,} products" if count > len(rows) else f"{count:,} products"
    body = f"""
<h1>Products</h1>
<form class="filters" method="get" action="/products">
  <input type="search" name="q" value="{esc(text)}" placeholder="Search product names" aria-label="Search">
  <select name="category" aria-label="Category">{options}</select>
  <select name="sort" aria-label="Sort">{sort_options}</select>
  <label><input type="checkbox" name="sale" value="1"{" checked" if on_sale else ""}> On sale</label>
  <label><input type="checkbox" name="corrected" value="1"{" checked" if corrected else ""}> Price corrected</label>
  <button type="submit">Search</button>
  <a href="/products">Clear</a>
</form>
<p class="muted">{shown}. Prices are the corrected ones; the last column shows the raw
regular / sale price, and the rule that flagged it, where the regular price was not trusted.</p>
<div class="card scroll"><table>
  <thead><tr><th>Product</th><th>Category</th><th>Price</th><th>Sale price</th><th>Discount</th>
    <th>Raw price / sale</th></tr></thead>
  <tbody>{table_rows}</tbody>
</table></div>"""
    return page("Products", body, "Products")


def missing_database_page(db_path):
    body = f"""
<h1>No data yet</h1>
<p>The app reads <code>{esc(db_path)}</code>, which does not exist yet. Run the pipeline first:</p>
<pre>python run_pipeline.py</pre>
<p>Or use the shared sample: <code>python run_pipeline.py --sample</code>, then
<code>python app.py --sample</code>.</p>"""
    return page("No data", body, "")


def handle(path, params, db_path):
    """Return (HTTP status, HTML) for one request."""
    if path not in ("/", "/products"):
        return 404, page("Not found", '<h1>Page not found</h1><p><a href="/">Back to the overview</a></p>', "")
    if not Path(db_path).exists():
        return 503, missing_database_page(db_path)
    with closing(connect(db_path)) as connection:
        if path == "/":
            return 200, overview_page(connection, first(params, "prices") or "corrected")
        return 200, products_page(connection, params)


STYLE = """
* { box-sizing: border-box; }
body { margin: 0; font: 15px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; color: #1f2933; background: #f5f7f8; }
a { color: #1d6fa5; }
.top { display: flex; gap: 24px; align-items: center; padding: 12px 24px; background: #fff; border-bottom: 1px solid #dde3e8; }
.top nav a { margin-right: 16px; text-decoration: none; color: #52606d; }
.top nav a.active { color: #1f2933; font-weight: 600; }
main { max-width: 1100px; margin: 0 auto; padding: 24px; display: flex; flex-direction: column; gap: 20px; }
h1 { margin: 0; font-size: 26px; }
h2 { margin: 0; font-size: 17px; }
.muted { color: #66727f; font-size: 13px; margin: 4px 0 12px; }
td .muted { margin: 0; }
.lede { margin: 0; font-size: 16px; }
.switch a { display: inline-block; padding: 4px 12px; margin-right: 6px; border: 1px solid #c3ccd5; border-radius: 16px; text-decoration: none; color: #52606d; font-size: 13px; }
.switch a.active { background: #1d6fa5; border-color: #1d6fa5; color: #fff; }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 420px), 1fr)); gap: 16px; }
.card { background: #fff; border: 1px solid #dde3e8; border-radius: 8px; padding: 18px; min-width: 0; }
.label { color: #66727f; font-size: 13px; }
.big { font-size: 30px; font-variant-numeric: tabular-nums; }
.card .muted:last-child { margin-bottom: 0; }
.bars { display: flex; flex-direction: column; gap: 6px; }
.bar-row { display: grid; grid-template-columns: minmax(90px, 34%) 1fr auto; gap: 10px; align-items: center; text-decoration: none; color: inherit; font-size: 13px; padding: 2px 4px; border-radius: 4px; }
.bar-row:hover { background: #eef3f7; }
.bar-label { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.bar-track { height: 16px; }
.bar { display: block; height: 100%; background: #2a6f97; border-radius: 3px; min-width: 2px; }
.bar-value { font-variant-numeric: tabular-nums; white-space: nowrap; }
.scroll { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
th, td { padding: 7px 10px; border-bottom: 1px solid #e6eaee; text-align: right; vertical-align: top; }
th:first-child, td:first-child { text-align: left; }
th { color: #66727f; font-size: 13px; font-weight: 600; }
.filters { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
.filters input[type=search] { flex: 1 1 220px; }
.filters input, .filters select, .filters button { font: inherit; padding: 6px 8px; border: 1px solid #c3ccd5; border-radius: 6px; background: #fff; }
.filters button { background: #1d6fa5; border-color: #1d6fa5; color: #fff; cursor: pointer; }
pre, code { background: #eef1f4; padding: 2px 6px; border-radius: 4px; }
pre { padding: 10px; }
"""


class Handler(BaseHTTPRequestHandler):
    db_path = Path("output/prices.db")

    def do_GET(self):
        url = urlparse(self.path)
        try:
            status, body = handle(url.path, parse_qs(url.query), self.db_path)
        except sqlite3.Error as error:
            status, body = 500, page("Error", f"<h1>Database error</h1><p>{esc(error)}</p>", "")
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main():
    parser = argparse.ArgumentParser(description="Browse the pipeline's results at http://localhost.")
    parser.add_argument("--sample", action="store_true", help="use output/sample/prices.db")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    Handler.db_path = Path("output/sample/prices.db" if args.sample else "output/prices.db")
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Reading {Handler.db_path}")
    print(f"Open http://localhost:{args.port}/ (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
