import sqlite3, time, json, os, re, pandas as pd


# Generate SQLite DB with small test dataset
conn = sqlite3.connect("recent_sales.db")
cur = conn.cursor()

# Create sample table
cur.execute("""
CREATE TABLE IF NOT EXISTS sales (
    id INTEGER PRIMARY KEY,
    item TEXT,
    qty INTEGER,
    price REAL,
    sale_date TEXT
)
""")

# Insert test data
cur.executemany(
    """
INSERT INTO sales (item, qty, price, sale_date)
VALUES (?,?,?,?)
""",
    [
        ("Bible", 3, 12.99, "2024-05-01"),
        ("Rosary", 5, 5.99, "2024-05-01"),
        ("Bible", 2, 12.99, "2024-05-03"),
        ("Prayer Card", 4, 1.50, "2024-05-03"),
        ("Crucifix", 1, 24.99, "2024-05-04"),
        ("Bible", 6, 12.99, "2024-05-04"),
        ("Hymnal", 2, 18.00, "2024-05-04"),
        ("Bible", 1, 12.99, "2024-05-05"),
    ],
)
conn.commit()
conn.close()
print("recent_sales.db ready")

conn = sqlite3.connect("recent_sales.db")
count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
print("rows:", count)
