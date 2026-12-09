"""
Sync the microservice topology into ServiceNow CMDB and raise Change / Incident records.

Environment variables (never hard-code secrets):
  SN_INSTANCE              e.g. https://dev12345.service-now.com
  SN_TOKEN                 OAuth bearer token (preferred), OR
  SN_USER / SN_PASSWORD    basic auth for an integration user
  HOST_NAME                EC2 host name, e.g. minikube-ec2-01   (default: minikube-ec2-01)
  HOST_IP                  EC2 IP, informational                 (optional)
  APP_VERSION              e.g. 1.0.0                            (default: 1.0.0)

Usage:
  python tools/servicenow_cmdb.py sync
  python tools/servicenow_cmdb.py change   --summary "Release shop 1.0.0" [--ci cmdb-gateway-service]
  python tools/servicenow_cmdb.py incident --summary "Orders health check failing" [--ci cmdb-orders-service]
"""

import argparse
import os
import sys

import requests

SN_INSTANCE = os.environ.get("SN_INSTANCE", "").rstrip("/")
SN_TOKEN = os.environ.get("SN_TOKEN")
SN_USER = os.environ.get("SN_USER")
SN_PASSWORD = os.environ.get("SN_PASSWORD")
TIMEOUT = 30

# Relationship type names as they exist in cmdb_rel_type on a standard instance.
REL_RUNS_ON = "Runs on::Runs"           # parent runs on child
REL_DEPENDS_ON = "Depends on::Used by"  # parent depends on child

# ---- Topology -------------------------------------------------------------
# Business service (what the business sees) -> app services -> databases -> host.
BUSINESS_SERVICE = "Cmdb Demo Shop"
APP_CIS = {
    "frontend": "cmdb-frontend-service",
    "gateway": "cmdb-gateway-service",
    "catalog": "cmdb-catalog-service",
    "orders": "cmdb-orders-service",
}
DB_CIS = {
    "catalog": "catalog-db",
    "orders": "orders-db",
}
DEFAULT_CHANGE_CI = APP_CIS["gateway"]

session = requests.Session()
session.headers.update({"Accept": "application/json", "Content-Type": "application/json"})
if SN_TOKEN:
    session.headers["Authorization"] = f"Bearer {SN_TOKEN}"
elif SN_USER and SN_PASSWORD:
    session.auth = (SN_USER, SN_PASSWORD)


def require_config():
    if not SN_INSTANCE:
        sys.exit("SN_INSTANCE is not set")
    if not SN_TOKEN and not (SN_USER and SN_PASSWORD):
        sys.exit("Set SN_TOKEN, or SN_USER and SN_PASSWORD")


def table_url(table):
    return f"{SN_INSTANCE}/api/now/table/{table}"


def find_one(table, query, fields="sys_id,name"):
    r = session.get(
        table_url(table),
        params={"sysparm_query": query, "sysparm_limit": 1, "sysparm_fields": fields},
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    result = r.json()["result"]
    return result[0] if result else None


def upsert_ci(table, name, attributes):
    """Create the CI if no record with this name exists in the table, otherwise update it."""
    existing = find_one(table, f"name={name}")
    if existing:
        r = session.patch(f"{table_url(table)}/{existing['sys_id']}", json=attributes, timeout=TIMEOUT)
    else:
        r = session.post(table_url(table), json={"name": name, **attributes}, timeout=TIMEOUT)
    r.raise_for_status()
    sys_id = r.json()["result"]["sys_id"]
    print(f"[CMDB] {table}: {name} -> {sys_id}")
    return sys_id


def upsert_relationship(parent_id, child_id, rel_type_name):
    rel_type = find_one("cmdb_rel_type", f"name={rel_type_name}")
    if not rel_type:
        sys.exit(f"Relationship type not found in cmdb_rel_type: {rel_type_name}")

    query = f"parent={parent_id}^child={child_id}^type={rel_type['sys_id']}"
    if find_one("cmdb_rel_ci", query, fields="sys_id"):
        print(f"[REL] exists: {rel_type_name}")
        return

    r = session.post(
        table_url("cmdb_rel_ci"),
        json={"parent": parent_id, "child": child_id, "type": rel_type["sys_id"]},
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    print(f"[REL] created: {rel_type_name}")


def cmd_sync():
    host_name = os.environ.get("HOST_NAME", "minikube-ec2-01")
    host_ip = os.environ.get("HOST_IP", "")
    app_version = os.environ.get("APP_VERSION", "1.0.0")

    # Infrastructure context: the EC2 host that runs minikube
    host_id = upsert_ci(
        "cmdb_ci_linux_server",
        host_name,
        {"ip_address": host_ip, "short_description": "EC2 host running minikube",
         "operational_status": "1"},
    )
    # Kubernetes cluster running on the EC2 host
    cluster_id = upsert_ci(
        "cmdb_ci_cluster",
        "Minikube-K8s-Cluster",
        {"short_description": "Kubernetes cluster running Cmdb Demo Shop"},
    )

    # Business service: what the business sees
    biz_id = upsert_ci(
        "cmdb_ci_service",
        BUSINESS_SERVICE,
        {"short_description": "Demo shop: products and orders", "operational_status": "1"},
    )

    # Application context: one CI per microservice
    app_ids = {}
    descriptions = {
        "frontend": "Customer-facing web application for browsing products and placing orders",
        "gateway": "API gateway, single entry point for /api",
        "catalog": "Catalog service, products",
        "orders": "Orders service, orders and pricing via catalog",
    }
    for key, ci_name in APP_CIS.items():
        app_ids[key] = upsert_ci(
            "cmdb_ci_appl",
            ci_name,
            {"version": app_version, "short_description": descriptions[key],
             "operational_status": "1"},
        )

    # Database context: one database per service
    db_ids = {}
    for key, db_name in DB_CIS.items():
        db_ids[key] = upsert_ci(
            "cmdb_ci_db_instance",
            db_name,
            {"short_description": f"PostgreSQL database for {key} service",
             "operational_status": "1"},
        )

    # Relationships (these drive the dependency / service graphs in ServiceNow)
    upsert_relationship(biz_id, app_ids["gateway"], REL_DEPENDS_ON)
    upsert_relationship(biz_id, app_ids["frontend"], REL_DEPENDS_ON)
    upsert_relationship(app_ids["gateway"], app_ids["catalog"], REL_DEPENDS_ON)
    upsert_relationship(app_ids["gateway"], app_ids["orders"], REL_DEPENDS_ON)
    upsert_relationship(app_ids["orders"], app_ids["catalog"], REL_DEPENDS_ON)
    upsert_relationship(app_ids["catalog"], db_ids["catalog"], REL_DEPENDS_ON)
    upsert_relationship(app_ids["orders"], db_ids["orders"], REL_DEPENDS_ON)
    for key in APP_CIS:
        upsert_relationship(app_ids[key], cluster_id, REL_RUNS_ON)
    for key in DB_CIS:
        upsert_relationship(db_ids[key], cluster_id, REL_RUNS_ON)

    upsert_relationship(cluster_id, host_id, REL_RUNS_ON)
    print("Sync complete.")


def ci_sys_id(ci_name):
    ci = find_one("cmdb_ci_appl", f"name={ci_name}")
    if not ci:
        sys.exit(f"Application CI not found: {ci_name}. Run 'sync' first.")
    return ci["sys_id"]


def cmd_change(summary, ci_name):
    r = session.post(
        table_url("change_request"),
        json={
            "short_description": summary,
            "description": f"Automated change from the CI/CD pipeline for {ci_name}.",
            "type": "normal",
            "cmdb_ci": ci_sys_id(ci_name),
        },
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    result = r.json()["result"]
    print(f"[ITSM] Change request created: {result.get('number')} ({result['sys_id']})")


def cmd_incident(summary, ci_name):
    r = session.post(
        table_url("incident"),
        json={
            "short_description": summary,
            "description": f"Raised automatically for {ci_name}.",
            "cmdb_ci": ci_sys_id(ci_name),
        },
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    result = r.json()["result"]
    print(f"[ITSM] Incident created: {result.get('number')} ({result['sys_id']})")


def main():
    parser = argparse.ArgumentParser(description="ServiceNow CMDB / ITSM sync for the shop")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sync", help="Create/update CIs and relationships for the whole topology")
    p_change = sub.add_parser("change", help="Create a Change Request against a service CI")
    p_change.add_argument("--summary", required=True)
    p_change.add_argument("--ci", default=DEFAULT_CHANGE_CI)
    p_inc = sub.add_parser("incident", help="Create an Incident against a service CI")
    p_inc.add_argument("--summary", required=True)
    p_inc.add_argument("--ci", default=DEFAULT_CHANGE_CI)
    args = parser.parse_args()

    require_config()
    if args.cmd == "sync":
        cmd_sync()
    elif args.cmd == "change":
        cmd_change(args.summary, args.ci)
    elif args.cmd == "incident":
        cmd_incident(args.summary, args.ci)


if __name__ == "__main__":
    main()
