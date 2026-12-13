# Graph Report - graphify-app-only  (2026-12-13)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 54 nodes · 104 edges · 10 communities (4 shown, 6 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 2 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `0406c120`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- frontend/app.js
- catalog/app.py
- forward
- orders/app.py
- db_cursor
- get_product
- db_cursor
- requests
- create_order

## God Nodes (most connected - your core abstractions)
1. `db_cursor()` - 7 edges
2. `db_cursor()` - 7 edges
3. `forward()` - 6 edges
4. `create_order()` - 5 edges
5. `loadOrders()` - 4 edges
6. `loadProducts()` - 4 edges
7. `refreshAll()` - 4 edges
8. `setRows()` - 4 edges
9. `init_db_with_retry()` - 4 edges
10. `init_db_with_retry()` - 4 edges

## Surprising Connections (you probably didn't know these)
- `init_db()` --calls--> `db_cursor()`  [EXTRACTED]
  catalog/app.py → catalog/app.py  _Bridges community 1 → community 6_
- `init_db_with_retry()` --calls--> `time`  [EXTRACTED]
  catalog/app.py →   _Bridges community 1 → community 3_
- `forward()` --calls--> `requests`  [EXTRACTED]
  gateway/app.py →   _Bridges community 2 → community 8_
- `init_db()` --calls--> `db_cursor()`  [EXTRACTED]
  orders/app.py → orders/app.py  _Bridges community 3 → community 4_
- `create_order()` --calls--> `db_cursor()`  [EXTRACTED]
  orders/app.py → orders/app.py  _Bridges community 4 → community 9_

## Import Cycles
- None detected.

## Communities (10 total, 6 thin omitted)

### Community 0 - "frontend/app.js"
Cohesion: 0.44
Nodes (7): api(), cell(), loadHealth(), loadOrders(), loadProducts(), refreshAll(), setRows()

### Community 2 - "forward"
Cohesion: 0.53
Nodes (5): forward(), order(), orders(), product(), products()

### Community 4 - "db_cursor"
Cohesion: 0.53
Nodes (5): db_cursor(), get_order(), health(), list_orders(), order_dict()

### Community 5 - "get_product"
Cohesion: 0.50
Nodes (4): get_product(), health(), list_products(), product_dict()

## Knowledge Gaps
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `fetch_product()` connect `create_order` to `requests`, `orders/app.py`?**
  _High betweenness centrality (0.037) - this node is a cross-community bridge._
- **Why does `init_db_with_retry()` connect `catalog/app.py` to `orders/app.py`?**
  _High betweenness centrality (0.034) - this node is a cross-community bridge._