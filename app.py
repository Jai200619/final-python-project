"""
app.py
------
Simple Sales Manager -- a small Flask web app for managing sales records
(add / edit / delete) and viewing analytics, backed by SQLite and Pandas.

Just run it:
    python app.py

That's it -- no need to open a browser yourself. On start this:
  1. Opens in a native desktop window automatically, if the optional
     `pywebview` package is installed (see requirements.txt), or
  2. Otherwise auto-opens your default web browser to the dashboard.
Either way, the app is showing on screen by the time it's ready.
"""

import os
import threading
import time
import webbrowser

from flask import Flask, render_template, request, redirect, url_for, jsonify, flash

import database as db
import analytics as an

app = Flask(__name__)
app.secret_key = "dev-secret-key"  # only used for flash messages, fine for local use


def ensure_db():
    os.makedirs("data", exist_ok=True)
    db.init_db()
    if db.count_sales() == 0:
        db.seed_sample_data()


# ---------------------------------------------------------------------------
# Dashboard / analytics
# ---------------------------------------------------------------------------
@app.route("/")
def dashboard():
    df = db.get_all_sales_df()
    if df.empty:
        return render_template("dashboard.html", empty=True)

    return render_template(
        "dashboard.html",
        empty=False,
        kpis=an.kpis(df),
        top_products=an.top_products(df, 5),
        top_customers=an.top_customers(df, 5),
    )


@app.route("/api/charts")
def api_charts():
    """JSON endpoint the dashboard's Chart.js charts fetch from."""
    df = db.get_all_sales_df()
    if df.empty:
        return jsonify({})
    freq = request.args.get("freq", "D")
    return jsonify({
        "trend": an.revenue_trend(df, freq=freq),
        "category": an.revenue_by_category(df),
        "region": an.revenue_by_region(df),
        "status": an.status_breakdown(df),
        "payment": an.payment_method_breakdown(df),
    })


# ---------------------------------------------------------------------------
# Manage sales (CRUD)
# ---------------------------------------------------------------------------
@app.route("/sales")
def sales_list():
    search = request.args.get("search", "").strip()
    category = request.args.get("category", "")
    region = request.args.get("region", "")
    status = request.args.get("status", "")
    page = max(1, int(request.args.get("page", 1)))
    per_page = 20

    rows = db.get_sales(search=search or None, category=category or None,
                         region=region or None, status=status or None,
                         limit=per_page, offset=(page - 1) * per_page)
    total = db.count_sales(search=search or None, category=category or None,
                            region=region or None, status=status or None)
    total_pages = max(1, (total + per_page - 1) // per_page)

    return render_template(
        "sales.html",
        rows=rows,
        categories=db.get_distinct("category"),
        regions=db.get_distinct("region"),
        statuses=["Completed", "Cancelled", "Returned"],
        search=search, category=category, region=region, status=status,
        page=page, total_pages=total_pages, total=total,
    )


@app.route("/sales/add", methods=["GET", "POST"])
def sales_add():
    if request.method == "POST":
        try:
            db.add_sale(
                sale_date=request.form["sale_date"],
                customer=request.form["customer"].strip(),
                product=request.form["product"].strip(),
                category=request.form["category"].strip(),
                region=request.form["region"],
                quantity=int(request.form["quantity"]),
                unit_price=float(request.form["unit_price"]),
                payment_method=request.form["payment_method"],
                status=request.form["status"],
            )
            flash("Sale added.", "success")
            return redirect(url_for("sales_list"))
        except (KeyError, ValueError) as e:
            flash(f"Could not add sale: {e}", "error")

    return render_template(
        "sale_form.html", mode="add", sale=None,
        categories=CATEGORY_CHOICES, regions=REGION_CHOICES,
        payment_methods=PAYMENT_CHOICES, statuses=["Completed", "Cancelled", "Returned"],
    )


@app.route("/sales/edit/<int:sale_id>", methods=["GET", "POST"])
def sales_edit(sale_id):
    sale = db.get_sale(sale_id)
    if sale is None:
        flash("Sale not found.", "error")
        return redirect(url_for("sales_list"))

    if request.method == "POST":
        try:
            db.update_sale(
                sale_id=sale_id,
                sale_date=request.form["sale_date"],
                customer=request.form["customer"].strip(),
                product=request.form["product"].strip(),
                category=request.form["category"].strip(),
                region=request.form["region"],
                quantity=int(request.form["quantity"]),
                unit_price=float(request.form["unit_price"]),
                payment_method=request.form["payment_method"],
                status=request.form["status"],
            )
            flash("Sale updated.", "success")
            return redirect(url_for("sales_list"))
        except (KeyError, ValueError) as e:
            flash(f"Could not update sale: {e}", "error")

    return render_template(
        "sale_form.html", mode="edit", sale=sale,
        categories=CATEGORY_CHOICES, regions=REGION_CHOICES,
        payment_methods=PAYMENT_CHOICES, statuses=["Completed", "Cancelled", "Returned"],
    )


@app.route("/sales/delete/<int:sale_id>", methods=["POST"])
def sales_delete(sale_id):
    db.delete_sale(sale_id)
    flash("Sale deleted.", "success")
    return redirect(url_for("sales_list"))


@app.route("/reset-data", methods=["POST"])
def reset_data():
    n = db.seed_sample_data(reset=True)
    flash(f"Sample data regenerated ({n:,} sales).", "success")
    return redirect(url_for("dashboard"))


# Static choice lists for the add/edit form dropdowns
CATEGORY_CHOICES = ["Electronics", "Home & Kitchen", "Apparel", "Office Supplies", "Sports & Outdoors"]
REGION_CHOICES = ["North", "South", "East", "West", "Central"]
PAYMENT_CHOICES = ["Credit Card", "Debit Card", "UPI", "PayPal", "Cash on Delivery"]


HOST, PORT = "127.0.0.1", 5000
URL = f"http://{HOST}:{PORT}"


def _run_flask(use_reloader=False, debug=False):
    app.run(host=HOST, port=PORT, debug=debug, use_reloader=use_reloader)


if __name__ == "__main__":
    ensure_db()

    try:
        # Optional: if pywebview is installed, show the app in its own native
        # desktop window instead of a browser tab. Flask runs in a background
        # thread; the window is the main-thread, blocking UI.
        import webview

        server_thread = threading.Thread(target=_run_flask, daemon=True)
        server_thread.start()
        time.sleep(1)  # give Flask a moment to bind the port before loading it

        webview.create_window("Simple Sales Manager", URL, width=1200, height=820, min_size=(900, 600))
        webview.start()

    except ImportError:
        # Fallback: no pywebview installed -- just auto-open the default
        # browser once the server is ready, so there's still nothing to
        # do manually.
        threading.Timer(1.2, lambda: webbrowser.open(URL)).start()
        _run_flask(use_reloader=False, debug=True)
