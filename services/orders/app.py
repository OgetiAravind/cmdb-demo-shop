"""Orders service: owns orders (database: orders). Calls catalog to price items."""
import os
import time
from contextlib import contextmanager

import psycopg2
import requests
from flask import Flask, jsonify, request

app = Flask(__name__)
SERVICE = "orders"

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "postgres"),
    "port": int(os.environ.get("DB_PORT", "5432")),
    "dbname": os.environ.get("DB_NAME", "orders"),
    "user": os.environ.get("DB_USER", "orders_user"),
    "password": os.environ.get("DB_PASSWORD", ""),
}
CATALOG_URL = os.environ.get("CATALOG_URL", "http://catalog:80").rstrip("/")


@contextmanager
def db_cursor():
    conn = psycopg2.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cur:
            yield cur
        conn.commit()
    finally:
        conn.close()


def init_db():
    with db_cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id SERIAL PRIMARY KEY,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price NUMERIC(10, 2) NOT NULL,
                total NUMERIC(10, 2) NOT NULL,
                status TEXT NOT NULL DEFAULT 'CREATED',
                created_at TIMESTAMP DEFAULT now()
            )
            """
        )


def init_db_with_retry(attempts=30, delay=2):
    """Postgres may still be starting; retry instead of silently skipping table creation."""
    for attempt in range(1, attempts + 1):
        try:
            init_db()
            return
        except Exception as exc:
            print(f"init_db attempt {attempt} failed: {exc}", flush=True)
            time.sleep(delay)


init_db_with_retry()


def order_dict(row):
    return {
        "id": row[0],
        "product_id": row[1],
        "quantity": row[2],
        "unit_price": float(row[3]),
        "total": float(row[4]),
        "status": row[5],
        "created_at": row[6].isoformat(),
    }


def fetch_product(product_id):
    """Return the product JSON from the catalog service, or None if it does not exist."""
    resp = requests.get(f"{CATALOG_URL}/products/{product_id}", timeout=5)
    if resp.status_code == 404:
        return None
    resp.raise_for_status()
    return resp.json()


@app.get("/health")
def health():
    try:
        with db_cursor() as cur:
            cur.execute("SELECT 1")
        return jsonify(service=SERVICE, status="ok", database="ok")
    except Exception as exc:
        return jsonify(service=SERVICE, status="degraded", database=str(exc)), 503


@app.get("/orders")
def list_orders():
    with db_cursor() as cur:
        cur.execute(
            "SELECT id, product_id, quantity, unit_price, total, status, created_at "
            "FROM orders ORDER BY id"
        )
        return jsonify([order_dict(r) for r in cur.fetchall()])


@app.get("/orders/<int:order_id>")
def get_order(order_id):
    with db_cursor() as cur:
        cur.execute(
            "SELECT id, product_id, quantity, unit_price, total, status, created_at "
            "FROM orders WHERE id = %s",
            (order_id,),
        )
        row = cur.fetchone()
    if not row:
        return jsonify(error="order not found"), 404
    return jsonify(order_dict(row))


@app.post("/orders")
def create_order():
    data = request.get_json(silent=True) or {}
    try:
        product_id = int(data.get("product_id"))
        quantity = int(data.get("quantity"))
    except (TypeError, ValueError):
        return jsonify(error="'product_id' and 'quantity' must be integers"), 400
    if quantity < 1:
        return jsonify(error="'quantity' must be at least 1"), 400

    try:
        product = fetch_product(product_id)
    except requests.RequestException as exc:
        return jsonify(error=f"catalog service unavailable: {exc}"), 503
    if product is None:
        return jsonify(error="unknown product_id"), 404

    unit_price = float(product["price"])
    total = round(unit_price * quantity, 2)
    with db_cursor() as cur:
        cur.execute(
            "INSERT INTO orders (product_id, quantity, unit_price, total) "
            "VALUES (%s, %s, %s, %s) "
            "RETURNING id, product_id, quantity, unit_price, total, status, created_at",
            (product_id, quantity, unit_price, total),
        )
        row = cur.fetchone()
    return jsonify(order_dict(row)), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
