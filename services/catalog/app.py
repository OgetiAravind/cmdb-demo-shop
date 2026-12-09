"""Catalog service: owns the products data (database: catalog)."""
import os
import time
from contextlib import contextmanager

import psycopg2
from flask import Flask, jsonify, request

app = Flask(__name__)
SERVICE = "catalog"

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "postgres"),
    "port": int(os.environ.get("DB_PORT", "5432")),
    "dbname": os.environ.get("DB_NAME", "catalog"),
    "user": os.environ.get("DB_USER", "catalog_user"),
    "password": os.environ.get("DB_PASSWORD", ""),
}

SEED_PRODUCTS = [("Laptop", 999.00), ("Mouse", 25.50), ("Keyboard", 59.99)]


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
            CREATE TABLE IF NOT EXISTS products (
                id SERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                price NUMERIC(10, 2) NOT NULL
            )
            """
        )
        cur.execute("SELECT COUNT(*) FROM products")
        if cur.fetchone()[0] == 0:
            cur.executemany("INSERT INTO products (name, price) VALUES (%s, %s)", SEED_PRODUCTS)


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


def product_dict(row):
    return {"id": row[0], "name": row[1], "price": float(row[2])}


@app.get("/health")
def health():
    try:
        with db_cursor() as cur:
            cur.execute("SELECT 1")
        return jsonify(service=SERVICE, status="ok", database="ok")
    except Exception as exc:
        return jsonify(service=SERVICE, status="degraded", database=str(exc)), 503


@app.get("/products")
def list_products():
    with db_cursor() as cur:
        cur.execute("SELECT id, name, price FROM products ORDER BY id")
        return jsonify([product_dict(r) for r in cur.fetchall()])


@app.get("/products/<int:product_id>")
def get_product(product_id):
    with db_cursor() as cur:
        cur.execute("SELECT id, name, price FROM products WHERE id = %s", (product_id,))
        row = cur.fetchone()
    if not row:
        return jsonify(error="product not found"), 404
    return jsonify(product_dict(row))


@app.post("/products")
def create_product():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    try:
        price = round(float(data.get("price")), 2)
    except (TypeError, ValueError):
        return jsonify(error="'price' must be a number"), 400
    if not name or price < 0:
        return jsonify(error="'name' is required and 'price' must be >= 0"), 400
    with db_cursor() as cur:
        cur.execute(
            "INSERT INTO products (name, price) VALUES (%s, %s) RETURNING id, name, price",
            (name, price),
        )
        row = cur.fetchone()
    return jsonify(product_dict(row)), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
