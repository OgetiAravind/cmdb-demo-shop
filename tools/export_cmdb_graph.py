import json
import os
import sys
from pathlib import Path

import requests

INSTANCE = os.environ.get("SN_INSTANCE", "").rstrip("/")
TOKEN = os.environ.get("SN_TOKEN")
TIMEOUT = 30

CI_NAMES = [
    "minikube-ec2-01",
    "Minikube-K8s-Cluster",
    "Cmdb Demo Shop",
    "cmdb-frontend-service",
    "cmdb-gateway-service",
    "cmdb-catalog-service",
    "cmdb-orders-service",
    "catalog-db",
    "orders-db",
]

OUTPUT_DIR = Path("servicenow-graph")
OUTPUT_FILE = OUTPUT_DIR / "cmdb-graph.json"

session = requests.Session()
session.headers.update({
    "Accept": "application/json",
    "Authorization": f"Bearer {TOKEN}",
})


def get_records(table, query, fields):
    url = f"{INSTANCE}/api/now/table/{table}"

    response = session.get(
        url,
        params={
            "sysparm_query": query,
            "sysparm_fields": fields,
            "sysparm_display_value": "all",
            "sysparm_limit": 1000,
        },
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    return response.json().get("result", [])


def reference_value(value):
    if isinstance(value, dict):
        return {
            "sys_id": value.get("value"),
            "display_value": value.get("display_value"),
        }
    return {"sys_id": value, "display_value": value}


def main():
    if not INSTANCE or not TOKEN:
        sys.exit("SN_INSTANCE or SN_TOKEN is missing. Run snlogin first.")

    print("Fetching Configuration Items from ServiceNow...")

    query = "nameIN" + ",".join(CI_NAMES)

    records = get_records(
        "cmdb_ci",
        query,
        "sys_id,name,sys_class_name,ip_address,operational_status",
    )

    nodes = []
    sys_ids = set()

    for ci in records:
        sys_id = reference_value(ci.get("sys_id"))["sys_id"]
        if not sys_id:
            continue

        sys_ids.add(sys_id)

        nodes.append({
            "id": sys_id,
            "label": reference_value(ci.get("name"))["display_value"],
            "type": reference_value(ci.get("sys_class_name"))["display_value"],
            "ip_address": reference_value(ci.get("ip_address"))["display_value"],
            "operational_status": reference_value(ci.get("operational_status"))["display_value"],
            "source": "servicenow_cmdb",
        })

    print(f"Retrieved {len(nodes)} CIs.")

    if not sys_ids:
        sys.exit("No CIs found. Check the ServiceNow instance and CI names.")

    print("Fetching CI relationships...")

    ids = ",".join(sys_ids)
    relationship_query = f"parentIN{ids}^childIN{ids}"

    relationships = get_records(
        "cmdb_rel_ci",
        relationship_query,
        "sys_id,parent,child,type",
    )

    links = []

    for rel in relationships:
        parent = reference_value(rel.get("parent"))
        child = reference_value(rel.get("child"))
        rel_type = reference_value(rel.get("type"))

        if not parent["sys_id"] or not child["sys_id"]:
            continue

        links.append({
            "id": rel.get("sys_id"),
            "source": parent["sys_id"],
            "target": child["sys_id"],
            "relation": rel_type["display_value"],
            "relationship_type_id": rel_type["sys_id"],
            "source_system": "servicenow_cmdb",
        })

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    graph = {
        "source": "ServiceNow CMDB",
        "nodes": nodes,
        "links": links,
    }

    OUTPUT_FILE.write_text(json.dumps(graph, indent=2))

    print("\nCMDB graph export completed.")
    print(f"Nodes: {len(nodes)}")
    print(f"Relationships: {len(links)}")
    print(f"Output: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
