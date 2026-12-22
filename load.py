"""Step 5: save clean data in SQLite, and run the queries in queries.sql."""
import sqlite3
from contextlib import closing

import pandas as pd


def load(clean, db_path):
    with closing(sqlite3.connect(db_path)) as connection:
        clean.to_sql("products", connection, if_exists="replace", index=False)


def read_queries(path):
    """Split queries.sql at each '-- name:' line. Returns name -> SQL."""
    queries = {}
    name = None
    with open(path, encoding="utf-8") as file:
        for line in file:
            if line.startswith("-- name:"):
                name = line.split(":", 1)[1].strip()
                queries[name] = ""
            elif name and not line.lstrip().startswith("--"):
                queries[name] += line
    return {key: sql.strip() for key, sql in queries.items()}


def run_query(sql, db_path):
    with closing(sqlite3.connect(db_path)) as connection:
        return pd.read_sql_query(sql, connection)
