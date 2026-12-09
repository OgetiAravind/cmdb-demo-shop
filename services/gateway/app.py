"""API gateway: single entry point that routes /api/* to the catalog and orders services."""
import os

import requests
from flask import Flask, Response, jsonify, request

app = Flask(__name__)
SERVICE = "gateway"

CATALOG_URL = os.environ.get("CATALOG_URL", "http://catalog:80").rstrip("/")
ORDERS_URL = os.environ.get("ORDERS_URL", "http://orders:80").rstrip("/")


def forward(base_url, path):
    try:
        resp = requests.request(
            method=request.method,
            url=f"{base_url}{path}",
            params=request.args,
            json=request.get_json(silent=True),
            timeout=10,
        )
    except requests.RequestException as exc:
        return jsonify(error=f"upstream unavailable: {exc}"), 503
    return Response(
        resp.content,
        status=resp.status_code,
        content_type=resp.headers.get("Content-Type", "application/json"),
    )


def downstream_status(base_url):
    try:
        resp = requests.get(f"{base_url}/health", timeout=2)
        return "ok" if resp.status_code == 200 else f"http {resp.status_code}"
    except requests.RequestException as exc:
        return f"unreachable: {exc}"


@app.get("/health")
def health():
    deps = {"catalog": downstream_status(CATALOG_URL), "orders": downstream_status(ORDERS_URL)}
    all_ok = all(v == "ok" for v in deps.values())
    body = {"service": SERVICE, "status": "ok" if all_ok else "degraded", "dependencies": deps}
    return jsonify(body), (200 if all_ok else 503)


@app.route("/api/products", methods=["GET", "POST"])
def products():
    return forward(CATALOG_URL, "/products")


@app.route("/api/products/<int:product_id>", methods=["GET"])
def product(product_id):
    return forward(CATALOG_URL, f"/products/{product_id}")


@app.route("/api/orders", methods=["GET", "POST"])
def orders():
    return forward(ORDERS_URL, "/orders")


@app.route("/api/orders/<int:order_id>", methods=["GET"])
def order(order_id):
    return forward(ORDERS_URL, f"/orders/{order_id}")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
