"""Build the two original sales fixtures; authorize model-generated SQL at prepare time."""
import argparse
from contextlib import closing
import csv
import math
from dataclasses import dataclass
import os
from pathlib import Path
import sqlite3
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SCHEMAS = {"orders": ("sales_demo.db", "order_date"), "sales": ("recent_sales.db", "sale_date")}
FUNCTIONS = {"avg", "coalesce", "count", "date", "max", "min", "round", "strftime", "sum", "total"}
ROW_LIMIT = 50


def db_path(table: str, directory: Path = DATA) -> Path:
    return directory / SCHEMAS[table][0]


def initialize(table: str, directory: Path = DATA) -> Path:
    target = db_path(table, directory)
    if target.exists():
        return target
    directory.mkdir(parents=True, exist_ok=True)
    # Publish a complete database once, even with concurrent initializers.
    with tempfile.TemporaryDirectory(dir=directory) as stage:
        seed = Path(stage) / "fixture.db"
        with closing(sqlite3.connect(seed)) as conn, conn:
            conn.execute(f"CREATE TABLE {table}(id INTEGER PRIMARY KEY, item TEXT, qty INTEGER, "
                         f"price REAL, {SCHEMAS[table][1]} TEXT)")
            with (ROOT / "fixtures/transactions.csv").open(newline="") as f:
                rows = csv.DictReader(f)
                conn.executemany(f"INSERT INTO {table} VALUES(?,?,?,?,?)",
                                 ((r["id"], r["item"], r["qty"], r["price"], r["date"]) for r in rows))
        try:
            os.link(seed, target)
        except FileExistsError:
            pass
    return target


@dataclass(frozen=True)
class Result:
    columns: tuple[str, ...]
    rows: list[tuple]
    truncated: bool


class QueryError(ValueError):
    pass


def run_query(sql: str, table: str, directory: Path = DATA) -> Result:
    path = db_path(table, directory)
    if not isinstance(sql, str) or not sql.strip() or len(sql) > 4000 or "\x00" in sql:
        raise QueryError("Supply one SQL query of at most 4000 characters.")
    columns = {"id", "item", "qty", "price", SCHEMAS[table][1]}

    def authorize(action, name, detail, database, trigger):
        if trigger is None:
            if action == sqlite3.SQLITE_SELECT:
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_READ and name == table and database in ("main", None):
                if detail in columns or detail == "":  # SQLite can use an empty name for COUNT(*).
                    return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_FUNCTION and detail in FUNCTIONS:
                return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY

    try:
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=0.25)) as conn:
            conn.execute("PRAGMA query_only=ON")
            conn.execute("PRAGMA trusted_schema=OFF")
            for key, limit in [(sqlite3.SQLITE_LIMIT_LENGTH, 65536), (sqlite3.SQLITE_LIMIT_COLUMN, 32),
                               (sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 50), (sqlite3.SQLITE_LIMIT_COMPOUND_SELECT, 8),
                               (sqlite3.SQLITE_LIMIT_VDBE_OP, 20000)]:
                conn.setlimit(key, limit)
            # Validate the configured fixture before accepting any generated statement.
            actual = conn.execute("SELECT name, type FROM pragma_table_info(?) ORDER BY cid", (table,)).fetchall()
            required = [("id", "INTEGER"), ("item", "TEXT"), ("qty", "INTEGER"),
                        ("price", "REAL"), (SCHEMAS[table][1], "TEXT")]
            if actual != required:
                raise QueryError(f"Database does not match the expected {table} schema.")
            conn.set_authorizer(authorize)
            deadline = time.monotonic() + 0.5
            remaining = 200

            def interrupt():
                nonlocal remaining
                remaining -= 1
                return remaining <= 0 or time.monotonic() >= deadline

            conn.set_progress_handler(interrupt, 1000)
            cur = conn.execute(sql)
            if not cur.description:
                raise QueryError("Expected a result set.")
            labels = tuple(col[0] for col in cur.description)
            if len(set(labels)) != len(labels):
                raise QueryError("Use distinct output column aliases.")
            rows = cur.fetchmany(ROW_LIMIT + 1)
            visible = rows[:ROW_LIMIT]
            chars = 0
            for row in visible:
                for value in row:
                    if isinstance(value, bytes) or isinstance(value, float) and not math.isfinite(value):
                        raise QueryError("Expected JSON-compatible scalar results.")
                    if isinstance(value, str):
                        chars += len(value)
            if chars > 16000:
                raise QueryError("Returned text exceeds the result budget.")
            return Result(labels, visible, len(rows) > ROW_LIMIT)
    except (sqlite3.Error, MemoryError, OverflowError) as exc:
        raise QueryError(f"SQLite rejected the query or could not read the fixture: {exc}") from exc


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initialize the two independent synthetic SQLite databases.")
    parser.parse_args()
    for table in SCHEMAS:
        print(initialize(table).name)
