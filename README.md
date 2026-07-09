# Simple Sales Manager

A small, straightforward Flask web app for managing sales records and
viewing analytics — built with **Python, Flask, Pandas, and SQLite**.
No build step, no JavaScript framework, no database server: run one
command and open a page in your browser.

## What it does

- **Dashboard** — revenue/orders KPIs, a revenue trend chart (daily,
  weekly, or monthly), revenue by category and region, order status and
  payment method breakdowns, and top products/customers.
- **Manage Sales** — a searchable, filterable table of every sale, with
  add / edit / delete, backed directly by SQLite.
- Ships with a year of realistic seasonal sample data so it's useful the
  moment you run it.

## Project structure

```
simple_sales_app/
├── app.py                  # Flask routes (run this)
├── database.py              # SQLite access + sample data generator
├── analytics.py              # Pandas analysis functions
├── requirements.txt
├── data/
│   └── sales.db               # created automatically on first run
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   ├── sales.html
│   └── sale_form.html
└── static/
    └── style.css
```

## Setup

```bash
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

That's it — **you don't need to open a browser yourself.** The database
and a year of sample sales are created automatically the first time you
run it, and the dashboard opens on its own:

- By default, it auto-opens in your system's default web browser a
  moment after the server starts.
- If you'd rather have it open as its own desktop window (no browser
  chrome, tabs, or address bar), install one extra package:

  ```bash
  pip install pywebview
  ```

  With `pywebview` installed, `python app.py` automatically detects it
  and opens the app in a native window instead — same app, just
  windowed. Nothing else changes; no flag needed.

  Note: on Linux, `pywebview` needs a system GTK or Qt webview backend
  (e.g. `sudo apt install python3-gi gir1.2-webkit2-4.0` on Debian/Ubuntu)
  — this is a one-time OS-level dependency, not a Python package.
  Windows and macOS work out of the box with just `pip install pywebview`.

## Using it

- **Dashboard** (`/`) — the analytics home page. Switch the trend chart
  between Daily / Weekly / Monthly with the dropdown. Use "Regenerate
  sample data" to wipe the sample data and generate a fresh random set
  (a confirmation dialog protects against accidental clicks).
- **Manage Sales** (`/sales`) — search by customer or product name, or
  filter by category / region / status. Click **+ Add Sale** to record
  a new one, the pencil icon to edit, or the trash icon to delete.

## Using your own data

Everything reads from one table: `sales` in `data/sales.db`, with
columns `id, sale_date, customer, product, category, region, quantity,
unit_price, total, payment_method, status`. To load your own data,
either:

1. Write your records into that same schema, or
2. Import a CSV yourself with a quick Pandas script:

   ```python
   import pandas as pd, sqlite3
   df = pd.read_csv("your_sales.csv")   # match the column names above
   conn = sqlite3.connect("data/sales.db")
   df.to_sql("sales", conn, if_exists="append", index=False)
   ```

## Extending it

- **New chart or metric**: add a function to `analytics.py` that takes
  the sales DataFrame and returns labels/values, then wire it into the
  `/api/charts` route in `app.py` and add a `<canvas>` + Chart.js block
  in `dashboard.html`.
- **New field on a sale** (e.g. a discount): add the column in
  `database.py`'s `init_db()`, thread it through `add_sale`/`update_sale`,
  and add an input to `sale_form.html`.

## Tech stack

- **Flask** — routes and templating (Jinja2)
- **SQLite** (via `sqlite3`) — storage, one table, no server required
- **Pandas** — aggregation for the dashboard's analytics
- **Chart.js** (via CDN) — the charts on the dashboard
