"""
database.py
-----------
All SQLite access for the Simple Sales Manager, in one place: schema
creation, sample data seeding, and the CRUD/query functions the Flask
app calls.

A single `sales` table keeps this easy to understand and extend --
each row is one sale (one product, one customer, one date).
"""

import random
import sqlite3
from datetime import datetime, timedelta

DB_PATH = "data/sales.db"

CATEGORIES = {
    "Electronics": ["Wireless Earbuds", "4K Monitor", "Mechanical Keyboard", "Smartwatch", "Bluetooth Speaker"],
    "Home & Kitchen": ["Air Fryer", "Coffee Maker", "Cookware Set", "Vacuum Cleaner", "Blender"],
    "Apparel": ["Running Shoes", "Denim Jacket", "Wool Sweater", "Yoga Pants", "Rain Jacket"],
    "Office Supplies": ["Ergonomic Chair", "Standing Desk", "Notebook Pack", "Desk Lamp", "Printer Paper"],
    "Sports & Outdoors": ["Yoga Mat", "Camping Tent", "Dumbbell Set", "Cycling Helmet", "Water Bottle"],
}
REGIONS = ["North", "South", "East", "West", "Central"]
PAYMENT_METHODS = ["Credit Card", "Debit Card", "UPI", "PayPal", "Cash on Delivery"]
FIRST_NAMES = ["Aarav", "Priya", "James", "Emma", "Liam", "Olivia", "Noah", "Ava", "Rohan", "Diya",
               "Ethan", "Sophia", "Mason", "Isabella", "Arjun", "Ananya", "Lucas", "Mia"]
LAST_NAMES = ["Sharma", "Patel", "Smith", "Johnson", "Brown", "Taylor", "Anderson", "Gupta",
              "Reddy", "Williams", "Jones", "Kapoor", "Nair", "Chen"]


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create the sales table if it doesn't already exist."""
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_date TEXT NOT NULL,
            customer TEXT NOT NULL,
            product TEXT NOT NULL,
            category TEXT NOT NULL,
            region TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            total REAL NOT NULL,
            payment_method TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Completed'
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(sale_date)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_sales_category ON sales(category)")
    conn.commit()
    conn.close()


def seed_sample_data(n_days=365, reset=True):
    """Populate the table with a year of realistic, seasonal sample sales."""
    conn = get_connection()
    if reset:
        conn.execute("DELETE FROM sales")

    random.seed(42)
    start = datetime.today() - timedelta(days=n_days)
    rows = []

    for day_offset in range(n_days):
        day = start + timedelta(days=day_offset)
        month = day.month
        seasonal = {1: .85, 2: .85, 3: .95, 4: 1, 5: 1, 6: .9, 7: .85, 8: .9,
                    9: 1, 10: 1.1, 11: 1.35, 12: 1.5}[month]
        weekend_bump = 1.2 if day.weekday() in (4, 5) else 1.0
        n_sales_today = max(1, int(random.gauss(6 * seasonal * weekend_bump, 2)))

        for _ in range(n_sales_today):
            category = random.choice(list(CATEGORIES.keys()))
            product = random.choice(CATEGORIES[category])
            customer = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
            region = random.choice(REGIONS)
            quantity = random.randint(1, 5)
            unit_price = round(random.uniform(15, 400), 2)
            total = round(quantity * unit_price, 2)
            payment_method = random.choice(PAYMENT_METHODS)
            status = random.choices(
                ["Completed", "Completed", "Completed", "Completed", "Cancelled", "Returned"],
                weights=[1, 1, 1, 1, 0.08, 0.1],
            )[0]
            rows.append((day.strftime("%Y-%m-%d"), customer, product, category, region,
                         quantity, unit_price, total, payment_method, status))

    conn.executemany("""
        INSERT INTO sales (sale_date, customer, product, category, region,
                            quantity, unit_price, total, payment_method, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, rows)
    conn.commit()
    conn.close()
    return len(rows)


# ---------------------------------------------------------------------------
# CRUD
# ---------------------------------------------------------------------------
def add_sale(sale_date, customer, product, category, region, quantity, unit_price,
             payment_method, status="Completed"):
    total = round(quantity * unit_price, 2)
    conn = get_connection()
    cur = conn.execute("""
        INSERT INTO sales (sale_date, customer, product, category, region,
                            quantity, unit_price, total, payment_method, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (sale_date, customer, product, category, region, quantity, unit_price,
          total, payment_method, status))
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id


def update_sale(sale_id, sale_date, customer, product, category, region, quantity,
                 unit_price, payment_method, status):
    total = round(quantity * unit_price, 2)
    conn = get_connection()
    conn.execute("""
        UPDATE sales
        SET sale_date=?, customer=?, product=?, category=?, region=?,
            quantity=?, unit_price=?, total=?, payment_method=?, status=?
        WHERE id=?
    """, (sale_date, customer, product, category, region, quantity, unit_price,
          total, payment_method, status, sale_id))
    conn.commit()
    conn.close()


def delete_sale(sale_id):
    conn = get_connection()
    conn.execute("DELETE FROM sales WHERE id=?", (sale_id,))
    conn.commit()
    conn.close()


def get_sale(sale_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM sales WHERE id=?", (sale_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_sales(search=None, category=None, region=None, status=None, limit=200, offset=0):
    conn = get_connection()
    sql = "SELECT * FROM sales WHERE 1=1"
    params = []
    if search:
        sql += " AND (customer LIKE ? OR product LIKE ?)"
        params += [f"%{search}%", f"%{search}%"]
    if category:
        sql += " AND category = ?"
        params.append(category)
    if region:
        sql += " AND region = ?"
        params.append(region)
    if status:
        sql += " AND status = ?"
        params.append(status)
    sql += " ORDER BY sale_date DESC, id DESC LIMIT ? OFFSET ?"
    params += [limit, offset]
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def count_sales(search=None, category=None, region=None, status=None):
    conn = get_connection()
    sql = "SELECT COUNT(*) AS c FROM sales WHERE 1=1"
    params = []
    if search:
        sql += " AND (customer LIKE ? OR product LIKE ?)"
        params += [f"%{search}%", f"%{search}%"]
    if category:
        sql += " AND category = ?"
        params.append(category)
    if region:
        sql += " AND region = ?"
        params.append(region)
    if status:
        sql += " AND status = ?"
        params.append(status)
    count = conn.execute(sql, params).fetchone()["c"]
    conn.close()
    return count


def get_distinct(column):
    conn = get_connection()
    rows = conn.execute(f"SELECT DISTINCT {column} FROM sales ORDER BY {column}").fetchall()
    conn.close()
    return [r[column] for r in rows]


def get_all_sales_df():
    """Return the full sales table as a pandas DataFrame for analytics."""
    import pandas as pd
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM sales", conn, parse_dates=["sale_date"])
    conn.close()
    return df
