// Cmdb Demo Shop frontend. Talks only to /api (proxied by nginx to the gateway).
(() => {
  "use strict";

  const money = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
  const $ = (id) => document.getElementById(id);

  async function api(path, options = {}) {
    const resp = await fetch(`/api${path}`, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
    const body = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      throw new Error(body.error || `Request failed (HTTP ${resp.status})`);
    }
    return body;
  }

  // Build cells with textContent only, so data from the API is never run as HTML.
  function cell(text) {
    const td = document.createElement("td");
    td.textContent = text;
    return td;
  }

  function setRows(tbody, rows, emptyText, columns) {
    tbody.replaceChildren();
    if (rows.length === 0) {
      const tr = document.createElement("tr");
      const td = cell(emptyText);
      td.colSpan = columns;
      tr.append(td);
      tbody.append(tr);
      return;
    }
    for (const row of rows) {
      const tr = document.createElement("tr");
      tr.append(...row.map(cell));
      tbody.append(tr);
    }
  }

  function setMessage(id, text, isError) {
    const el = $(id);
    el.textContent = text;
    el.classList.toggle("error", Boolean(isError));
  }

  async function loadHealth() {
    const badge = $("health");
    try {
      const resp = await fetch("/health");
      const body = await resp.json();
      const ok = body.status === "ok";
      badge.textContent = ok ? "All services healthy" : "Degraded";
      badge.className = `badge ${ok ? "ok" : "bad"}`;
    } catch {
      badge.textContent = "Gateway unreachable";
      badge.className = "badge bad";
    }
  }

  let products = [];

  async function loadProducts() {
    try {
      products = await api("/products");
      setRows(
        $("products-body"),
        products.map((p) => [p.id, p.name, money.format(p.price)]),
        "No products yet.",
        3
      );
      const select = $("order-product");
      const previous = select.value;
      select.replaceChildren(
        ...products.map((p) => {
          const opt = document.createElement("option");
          opt.value = String(p.id);
          opt.textContent = `${p.name} (${money.format(p.price)})`;
          return opt;
        })
      );
      if (previous) select.value = previous;
    } catch (err) {
      setRows($("products-body"), [], `Could not load products: ${err.message}`, 3);
    }
  }

  async function loadOrders() {
    try {
      const orders = await api("/orders");
      setRows(
        $("orders-body"),
        orders.map((o) => [
          o.id,
          o.product_id,
          o.quantity,
          money.format(o.unit_price),
          money.format(o.total),
          o.status,
          new Date(o.created_at).toLocaleString(),
        ]),
        "No orders yet.",
        7
      );
    } catch (err) {
      setRows($("orders-body"), [], `Could not load orders: ${err.message}`, 7);
    }
  }

  async function refreshAll() {
    await Promise.all([loadHealth(), loadProducts(), loadOrders()]);
  }

  $("order-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const productId = Number($("order-product").value);
    const quantity = Number($("order-qty").value);
    try {
      const order = await api("/orders", {
        method: "POST",
        body: JSON.stringify({ product_id: productId, quantity }),
      });
      setMessage("order-msg", `Order #${order.id} placed. Total ${money.format(order.total)}.`);
      await loadOrders();
    } catch (err) {
      setMessage("order-msg", err.message, true);
    }
  });

  $("product-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const name = $("product-name").value.trim();
    const price = Number($("product-price").value);
    try {
      const product = await api("/products", {
        method: "POST",
        body: JSON.stringify({ name, price }),
      });
      setMessage("product-msg", `Added ${product.name}.`);
      $("product-form").reset();
      await loadProducts();
    } catch (err) {
      setMessage("product-msg", err.message, true);
    }
  });

  $("refresh").addEventListener("click", refreshAll);

  refreshAll();
  setInterval(loadHealth, 30000);
})();
