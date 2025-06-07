import sqlite3, datetime as dt

conn = sqlite3.connect("sales_demo.db")
cur = conn.cursor()
cur.execute("""
CREATE TABLE IF NOT EXISTS orders(
id INTEGER PRIMARY KEY,
item TEXT,
qty INTEGER,
price REAL,
order_date TEXT
)
""")
cur.executemany(
    "INSERT INTO orders VALUES(?,?,?,?,?)",
    [
        (1, "Bible", 3, 12.99, "2024-05-01"),
        (2, "Rosary", 5, 5.99, "2024-05-01"),
        (3, "Bible", 2, 12.99, "2024-05-03"),
        (4, "Prayer Card", 4, 1.50, "2024-05-03"),
        (5, "Crucifix", 1, 24.99, "2024-05-04"),
        (6, "Bible", 6, 12.99, "2024-05-04"),
        (7, "Hymnal", 2, 18.00, "2024-05-04"),
        (8, "Bible", 1, 12.99, "2024-05-05"),
    ],
)
conn.commit()
conn.close()
print("sales_demo.db ready")
