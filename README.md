# Cmdb Demo Shop: microservices on EC2 + minikube, linked to ServiceNow

A small microservice application, deployed to minikube on EC2, with its topology synced to ServiceNow.

## Architecture

```
            ┌──────────────┐
browser ──▶ │   frontend   │  static site; proxies /api and /health (nginx)
            └──────┬───────┘
                   │
            ┌──────▼───────┐
            │   gateway    │  /api/* routes, /health aggregates downstream
            └──┬───────┬───┘
               │       │
        ┌──────▼─┐   ┌─▼──────┐  orders prices items by calling catalog
        │catalog │◀──│ orders │
        └───┬────┘   └────┬───┘
            │             │      one Postgres server, two databases
        ┌───▼─────────────▼───┐
        │ postgres (catalog,  │
        │ orders databases)   │
        └─────────────────────┘
```

| Service | Owns | Port (in cluster) | Talks to |
|---|---|---|---|
| `frontend` | nothing (static site + nginx) | 80 | gateway |
| `gateway` | nothing (stateless) | 80 | catalog, orders |
| `catalog` | products (database `catalog`) | 80 | postgres |
| `orders` | orders (database `orders`) | 80 | postgres, catalog |
| `postgres` | two databases | 5432 | none |

## ServiceNow mapping

| Context | ServiceNow table | CI name |
|---|---|---|
| Business service | `cmdb_ci_service` | `Cmdb Demo Shop` |
| Application | `cmdb_ci_appl` | `cmdb-gateway-service`, `cmdb-catalog-service`, `cmdb-orders-service` |
| Infrastructure | `cmdb_ci_linux_server` | `minikube-ec2-01` |
| Database | `cmdb_ci_db_instance` | `catalog-db`, `orders-db` |
| Relationships | `cmdb_rel_ci` | business service → gateway; gateway → catalog, orders; orders → catalog; each service → its DB; each app and DB → host |
| ITSM | `change_request`, `incident` | linked to the gateway CI by default |

## Project layout

```
cmdb-demo-shop/
├── services/
│   ├── frontend/  index.html, app.js, styles.css, nginx.conf, Dockerfile
│   ├── gateway/   app.py, requirements.txt, Dockerfile
│   ├── catalog/   app.py, requirements.txt, Dockerfile
│   └── orders/    app.py, requirements.txt, Dockerfile
├── k8s/
│   ├── postgres.yaml     Postgres + init ConfigMap (two databases), PVC, Service
│   ├── services.yaml     catalog, orders, gateway: Deployment + Service each
│   └── frontend.yaml     frontend: Deployment + Service
├── db/
│   └── init-databases.sh  same database setup, used by docker compose
├── tools/
│   └── servicenow_cmdb.py CMDB sync, change and incident CLI
├── scripts/
│   ├── 01-ec2-minikube-setup.sh   Docker, kubectl, minikube on EC2
│   ├── 02-deploy-to-minikube.sh   build 3 images in minikube, apply manifests
│   └── 03-servicenow-sync.sh      CMDB sync + change request
├── compose.yaml          local run with docker compose
└── README.md
```

---

## Phase 0: Prerequisites

| Item | What you need |
|---|---|
| AWS | An account where you can launch EC2, plus an SSH key pair (`.pem`) |
| ServiceNow | A dev/PDI or company instance, with an integration user that has CMDB write and ITSM create roles (ask the ServiceNow admin) |
| Laptop | Docker Desktop (for Phase 1), `ssh`, `scp` |
| Manager | Confirmation of the CMDB classes and relationship types your instance uses |

Never paste passwords or tokens into chat or files in this repo. Use AWS Secrets Manager or shell environment variables.

---

## Phase 1: Run everything locally with Docker Compose

From the project root in PowerShell:

```powershell
$env:POSTGRES_PASSWORD = "local-pg"
$env:CATALOG_DB_PASSWORD = "local-cat"
$env:ORDERS_DB_PASSWORD = "local-ord"
docker compose up --build
```

Wait until the logs show gunicorn listening on port 8080 for each service (the first start can take a minute). Then open **http://localhost:8080** in your browser to use the shop. The frontend is the only service published to your machine. To check the API from a second PowerShell window:

```powershell
Invoke-RestMethod http://localhost:8080/health
Invoke-RestMethod http://localhost:8080/api/products
Invoke-RestMethod -Method Post -Uri http://localhost:8080/api/orders -ContentType "application/json" -Body '{"product_id":1,"quantity":2}'
Invoke-RestMethod http://localhost:8080/api/orders
```

Expected: `/health` shows `"status":"ok"` with both dependencies `ok`. The order response has a `total` of 1998.0 for two laptops. Stop with `Ctrl+C`, then `docker compose down -v`.

---

## Phase 2: Launch the EC2 instance

1. AWS Console → **EC2 → Launch instance**
2. **Name:** `minikube-demo-01`
3. **AMI:** Ubuntu Server 22.04 or 24.04 LTS (x86_64)
4. **Instance type:** `t3.large` (2 vCPU, 8 GB RAM). This is the size the project is tuned for.
5. **Key pair:** choose or create one and download the `.pem`
6. **Storage:** 30 GB gp3, the full size you have. Docker, minikube, the images and Postgres data fit in this.
7. **Security group:** SSH (22) from **My IP only**. Do not open 8080 or 30080 to the internet.
8. Note the public IP (or attach an Elastic IP).

Connect from PowerShell:

```powershell
ssh -i C:\path\to\your-key.pem ubuntu@<EC2-PUBLIC-IP>
```

---

## Phase 3: Install Docker, kubectl and minikube

From your laptop, copy the project:

```powershell
scp -i C:\path\to\your-key.pem -r .\cmdb-demo-shop ubuntu@<EC2-PUBLIC-IP>:/home/ubuntu/
```

On EC2:

```bash
cd ~/cmdb-demo-shop
chmod +x scripts/*.sh
./scripts/01-ec2-minikube-setup.sh
```

Log out and back in (for the docker group), then check:

```bash
docker ps
minikube status
kubectl get nodes
```

---

## Phase 4: Deploy to minikube

On EC2, from `~/cmdb-demo-shop`:

```bash
export POSTGRES_PASSWORD='choose-one'
export CATALOG_DB_PASSWORD='choose-one'
export ORDERS_DB_PASSWORD='choose-one'
./scripts/02-deploy-to-minikube.sh
kubectl get pods
```

Expected: `postgres`, `catalog`, `orders`, `gateway` and `frontend` pods are all `Running` with `READY 1/1`. Each service runs one replica to fit the 8 GB host.

Check the host while it runs:

```bash
free -h        # keep "available" above about 1 GB
df -h /        # keep "avail" above about 5 GB; prune with: docker system prune -af (inside minikube: eval $(minikube docker-env); docker system prune -af)
kubectl top pods   # needs metrics-server; optional
```

Things that go wrong, and where to look:

```bash
kubectl describe pod <pod-name>
kubectl logs deployment/orders
kubectl logs deployment/postgres
```

Note: the two database users and databases are created only when the Postgres data volume is empty (first start). If you change a database password later, delete the PVC first (`kubectl delete pvc postgres-pvc`), which erases the data.

---

## Phase 5: Open the shop from your laptop

Two terminals.

**Terminal A, laptop** (keeps the tunnel open):

```powershell
ssh -i C:\path\to\your-key.pem -L 8080:localhost:8080 ubuntu@<EC2-PUBLIC-IP>
```

**Terminal B, inside the EC2 session from Terminal A:**

```bash
kubectl port-forward svc/frontend 8080:80
```

Open **http://localhost:8080** in your laptop browser. The page lists products, lets you add a product and place an order, and shows the orders table and the health status. The browser only talks to the frontend, which proxies `/api` to the gateway. Catalog, orders and Postgres stay inside the cluster.

The same API calls from Phase 1 also work through the tunnel, for example `http://localhost:8080/api/products`.

---

## Phase 6: ServiceNow CMDB, change and incident

### 6a. Confirm tables and relationship types

In ServiceNow, check that these tables exist (**All** → search, or `/sys_db_object_list.do`):

- `cmdb_ci_service` (business service), `cmdb_ci_appl`, `cmdb_ci_linux_server`, `cmdb_ci_db_instance`
- `cmdb_rel_ci`, `cmdb_rel_type`, `change_request`, `incident`

In `cmdb_rel_type`, confirm these names exist: `Runs on::Runs` and `Depends on::Used by`. If they differ, change `REL_RUNS_ON` and `REL_DEPENDS_ON` at the top of [tools/servicenow_cmdb.py](tools/servicenow_cmdb.py).

### 6b. Credentials

Preferred: an OAuth application for a dedicated integration user (**System OAuth → Application Registry**), used as `SN_TOKEN`. For a dev instance only, basic auth also works (`SN_USER` and `SN_PASSWORD`).

```bash
export SN_INSTANCE='https://<your-instance>.service-now.com'
export SN_TOKEN='<token>'
export HOST_NAME='minikube-ec2-01'
```

### 6c. Sync, then raise a change

```bash
cd ~/cmdb-demo-shop
./scripts/03-servicenow-sync.sh
```

Expected: `[CMDB]` lines for the host, business service, three apps and two DBs; `[REL] created` for each relationship (`exists` on re-runs); `[ITSM] Change request created: CHGxxxxxx`.

Re-running is safe: records are updated and relationships are not duplicated.

Other ITSM commands:

```bash
. .venv-sn/bin/activate
python tools/servicenow_cmdb.py incident --summary "Test incident: orders service" --ci cmdb-orders-service
```

### 6d. Verify in ServiceNow

| What to check | Where |
|---|---|
| Business service and app CIs | **Configuration → CI Explorer**, or list `cmdb_ci_service` / `cmdb_ci_appl` |
| Relationships | Open a CI → **Relationships** tab |
| Dependency view / graph | Open the business service CI → **Dependency views** (needs CMDB or Service Mapping licensed) |
| Change and incident | **Change → All** and **Incident → All**, search by number |

---

## Phase 7: Graphs for application, infrastructure and database context

The graphs come from the relationships synced in Phase 6:

- **Application context:** the business service → gateway → catalog and orders, with orders → catalog.
- **Infrastructure context:** the host `minikube-ec2-01` shows every app and DB running on it.
- **Database context:** `catalog-db` and `orders-db`, each linked to the service that owns it.

Confirm with the ServiceNow admin that Service Mapping or dependency views are licensed before promising a full topology graph in the demo.

---

## Phase 8 (secondary, later): Inference and unified graph

Start after Phases 1 to 7 work end to end:

1. Export the CI and relationship data from ServiceNow (Table API).
2. Add Kubernetes context: pods, services and nodes (`kubectl get -o json`), linked to the app CIs.
3. Add database context: schema or table metadata from each database.
4. Load everything into one graph store (Neo4j or Neptune).
5. Add inference rules, for example "if `catalog-db` is down, `catalog` and `orders` are impacted".

---

## Demo checklist

- [ ] `docker compose up` works locally (Phase 1)
- [ ] EC2 running; SSH works
- [ ] `minikube status` and `kubectl get nodes` healthy
- [ ] All pods `Running` `1/1`
- [ ] Shop page loads at http://localhost:8080 through the tunnel, and the health badge is green
- [ ] `/health` through the tunnel shows the gateway and both dependencies `ok`
- [ ] Order created through `/api/orders`
- [ ] `03-servicenow-sync.sh` ran without errors
- [ ] Business service, app, host and DB CIs visible, with relationships
- [ ] Change request and incident created
- [ ] Dependency view shows the three contexts

## Known limits

- Built and reviewed by reading. Nothing has been run here: Python, bash and Docker are not installed on this machine, and there is no access to your ServiceNow instance. Run Phase 1 first.
- Table and relationship names must match your instance (Phase 6a).
- Sized for one 8 GB / 30 GB EC2 host: minikube has 4 GB RAM, every service has one replica and one Gunicorn worker. Expect slow starts under load. Do not run `docker compose` on this host at the same time as minikube.
- Single host with one Postgres is for demo use only. No NetworkPolicy, TLS, or autoscaling yet.
- The gateway has no auth. Add it before exposing anything beyond the demo.
