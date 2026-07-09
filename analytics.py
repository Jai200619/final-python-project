"""
analytics.py
------------
Pandas-based analysis over the sales DataFrame. Each function returns
plain Python dicts/lists so they can be dropped straight into Flask's
`jsonify()` or a Jinja template.
"""

import pandas as pd


def kpis(df: pd.DataFrame) -> dict:
    completed = df[df["status"] == "Completed"]
    revenue = float(completed["total"].sum())
    orders = int(len(completed))
    customers = int(completed["customer"].nunique())
    aov = revenue / orders if orders else 0.0
    all_orders = len(df)
    cancelled_pct = (
        (all_orders - orders) / all_orders * 100 if all_orders else 0.0
    )
    return {
        "revenue": round(revenue, 2),
        "orders": orders,
        "customers": customers,
        "aov": round(aov, 2),
        "cancelled_pct": round(cancelled_pct, 1),
    }


def revenue_trend(df: pd.DataFrame, freq="D") -> dict:
    completed = df[df["status"] == "Completed"].copy()
    if completed.empty:
        return {"labels": [], "values": []}
    grouped = (
        completed.set_index("sale_date")
        .resample(freq)["total"]
        .sum()
        .reset_index()
    )
    labels = grouped["sale_date"].dt.strftime("%Y-%m-%d").tolist()
    values = grouped["total"].round(2).tolist()
    return {"labels": labels, "values": values}


def revenue_by_category(df: pd.DataFrame) -> dict:
    completed = df[df["status"] == "Completed"]
    grouped = completed.groupby("category")["total"].sum().sort_values(ascending=False)
    return {"labels": grouped.index.tolist(), "values": grouped.round(2).tolist()}


def revenue_by_region(df: pd.DataFrame) -> dict:
    completed = df[df["status"] == "Completed"]
    grouped = completed.groupby("region")["total"].sum().sort_values(ascending=False)
    return {"labels": grouped.index.tolist(), "values": grouped.round(2).tolist()}


def status_breakdown(df: pd.DataFrame) -> dict:
    grouped = df.groupby("status").size().sort_values(ascending=False)
    return {"labels": grouped.index.tolist(), "values": grouped.tolist()}


def payment_method_breakdown(df: pd.DataFrame) -> dict:
    completed = df[df["status"] == "Completed"]
    grouped = completed.groupby("payment_method").size().sort_values(ascending=False)
    return {"labels": grouped.index.tolist(), "values": grouped.tolist()}


def top_products(df: pd.DataFrame, n=5) -> list:
    completed = df[df["status"] == "Completed"]
    grouped = (
        completed.groupby("product")
        .agg(revenue=("total", "sum"), units=("quantity", "sum"))
        .sort_values("revenue", ascending=False)
        .head(n)
        .reset_index()
    )
    return grouped.round(2).to_dict(orient="records")


def top_customers(df: pd.DataFrame, n=5) -> list:
    completed = df[df["status"] == "Completed"]
    grouped = (
        completed.groupby("customer")
        .agg(revenue=("total", "sum"), orders=("id", "count"))
        .sort_values("revenue", ascending=False)
        .head(n)
        .reset_index()
    )
    return grouped.round(2).to_dict(orient="records")
