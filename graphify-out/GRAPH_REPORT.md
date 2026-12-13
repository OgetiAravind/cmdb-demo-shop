# Graph Report - cmdb-demo-shop  (2026-12-13)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 243 nodes · 325 edges · 14 communities (11 shown, 3 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 2 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `1d357f7f`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- labels
- containers
- ConfigMap postgres-init
- services
- environment
- catalog/app.py
- containers
- orders/app.py
- gateway/app.py
- spec
- containers
- app.js
- 03-servicenow-sync.sh
- init-databases.sh

## God Nodes (most connected - your core abstractions)
1. `containers` - 9 edges
2. `labels` - 9 edges
3. `containers` - 8 edges
4. `selector` - 8 edges
5. `containers` - 8 edges
6. `db_cursor()` - 7 edges
7. `db_cursor()` - 7 edges
8. `forward()` - 6 edges
9. `name` - 6 edges
10. `services` - 6 edges

## Surprising Connections (you probably didn't know these)
- `db_cursor()` --calls--> `psycopg2`  [EXTRACTED]
  services/orders/app.py →   _Bridges community 6 → community 8_
- `fetch_product()` --calls--> `requests`  [EXTRACTED]
  services/orders/app.py →   _Bridges community 6 → community 9_

## Import Cycles
- None detected.

## Communities (14 total, 3 thin omitted)

### Community 0 - "labels"
Cohesion: 0.06
Nodes (38): apiVersion, data, kind, metadata, 01-create-service-databases.sh, apiVersion, kind, metadata (+30 more)

### Community 1 - "containers"
Cohesion: 0.07
Nodes (33): image, imagePullPolicy, livenessProbe, name, ports, readinessProbe, resources, apiVersion (+25 more)

### Community 2 - "ConfigMap postgres-init"
Cohesion: 0.08
Nodes (29): env, image, imagePullPolicy, livenessProbe, name, ports, readinessProbe, resources (+21 more)

### Community 3 - "services"
Cohesion: 0.10
Nodes (25): metadata, apiVersion, kind, metadata, apiVersion, kind, metadata, Service catalog (+17 more)

### Community 4 - "environment"
Cohesion: 0.08
Nodes (23): CATALOG_DB_PASSWORD, CATALOG_URL, ORDERS_DB_PASSWORD, ORDERS_URL, POSTGRES_PASSWORD, POSTGRES_USER, build, depends_on (+15 more)

### Community 5 - "catalog/app.py"
Cohesion: 0.16
Nodes (16): build, condition, depends_on, environment, catalog, postgres, DB_HOST, DB_NAME (+8 more)

### Community 6 - "containers"
Cohesion: 0.23
Nodes (9): create_order(), db_cursor(), fetch_product(), get_order(), health(), init_db(), init_db_with_retry(), list_orders() (+1 more)

### Community 7 - "orders/app.py"
Cohesion: 0.13
Nodes (15): env, image, name, ports, readinessProbe, resources, volumeMounts, containers (+7 more)

### Community 8 - "gateway/app.py"
Cohesion: 0.26
Nodes (8): create_product(), db_cursor(), get_product(), health(), init_db(), init_db_with_retry(), list_products(), product_dict()

### Community 9 - "spec"
Cohesion: 0.25
Nodes (7): downstream_status(), forward(), health(), order(), orders(), product(), products()

### Community 10 - "containers"
Cohesion: 0.44
Nodes (7): api(), cell(), loadHealth(), loadOrders(), loadProducts(), refreshAll(), setRows()

## Knowledge Gaps
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `spec` connect `labels` to `orders/app.py`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **Should `labels` be split into smaller, more focused modules?**
  _Cohesion score 0.059379217273954114 - nodes in this community are weakly interconnected._
- **Why does `template` connect `orders/app.py` to `labels`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **Should `containers` be split into smaller, more focused modules?**
  _Cohesion score 0.0659536541889483 - nodes in this community are weakly interconnected._
- **Should `ConfigMap postgres-init` be split into smaller, more focused modules?**
  _Cohesion score 0.08374384236453201 - nodes in this community are weakly interconnected._
- **Should `services` be split into smaller, more focused modules?**
  _Cohesion score 0.10461538461538461 - nodes in this community are weakly interconnected._
- **Should `environment` be split into smaller, more focused modules?**
  _Cohesion score 0.08333333333333333 - nodes in this community are weakly interconnected._