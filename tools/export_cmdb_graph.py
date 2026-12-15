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

COMMON_FIELDS = [
    "sys_id", "name", "sys_class_name", "ip_address",
    "environment", "operational_status", "install_status",
    "fqdn", "dns_domain", "short_description",
    "discovery_source", "category", "subcategory",
    "manufacturer", "serial_number"
]

CLASS_FIELDS = {
    "cmdb_ci_linux_server": [
        "host_name", "os", "os_version", "kernel_release",
        "cpu_count", "cpu_core_count", "ram", "disk_space",
        "cpu_type", "cpu_speed", "default_gateway",
        "hardware_status", "virtual"
    ],
    "cmdb_ci_cluster": [
        "cluster_id", "cluster_version", "cluster_type",
        "cluster_status"
    ],
    "cmdb_ci_service": [
        "service_classification", "service_status",
        "busines_criticality", "used_for", "state",
        "version", "number"
    ],
    "cmdb_ci_appl": [
        "version", "edition", "install_directory",
        "config_directory", "tcp_port", "used_for"
    ],
    "cmdb_ci_db_instance": [
        "version", "edition", "tcp_port", "listener_name",
        "is_clustered", "install_directory", "config_file",
        "running_process_command"
    ],
}

OUTPUT_DIR = Path("servicenow-graph")
OUTPUT_FILE = OUTPUT_DIR / "cmdb-graph.json"

session = requests.Session()
session.headers.update({
    "Accept": "application/json",
    "Authorization": f"Bearer {TOKEN}",
})


def get_records(table, query, fields, display_value="false"):
    response = session.get(
        f"{INSTANCE}/api/now/table/{table}",
        params={
            "sysparm_query": query,
            "sysparm_fields": fields,
            "sysparm_display_value": display_value,
            "sysparm_limit": 1000,
        },
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    return response.json().get("result", [])


def get_record(table, sys_id, fields):
    response = session.get(
        f"{INSTANCE}/api/now/table/{table}/{sys_id}",
        params={
            "sysparm_fields": fields,
            "sysparm_display_value": "all",
        },
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    return response.json().get("result", {})


def normalize(value):
    if isinstance(value, dict):
        if "display_value" in value:
            return value.get("display_value") or value.get("value")
        return {
            key: normalize(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [normalize(item) for item in value]
    return value


def reference_value(value):
    if isinstance(value, dict):
        return value.get("value") or value.get("display_value")
    return value


def main():
    if not INSTANCE or not TOKEN:
        sys.exit("SN_INSTANCE or SN_TOKEN is missing. Run snlogin first.")

    print("Fetching Configuration Items from ServiceNow...")

    query = "nameIN" + ",".join(CI_NAMES)
    base_fields = "sys_id,name,sys_class_name"

    records = get_records(
        "cmdb_ci", query, base_fields, display_value="false"
    )

    nodes = []
    sys_ids = set()

    for ci in records:
        sys_id = ci.get("sys_id")
        table = ci.get("sys_class_name")

        if not sys_id or not table:
            continue

        fields = list(dict.fromkeys(
            COMMON_FIELDS + CLASS_FIELDS.get(table, [])
        ))

        print(f"Enriching: {ci.get('name')} ({table})")

        detail = get_record(table, sys_id, ",".join(fields))
        attributes = {}

        for key, value in detail.items():
            value = normalize(value)
            if value not in (None, "", [], {}):
                attributes[key] = value

        # Preserve important fields at the top level for compatibility.
        name = attributes.get("name") or ci.get("name")
        node_type = attributes.get("sys_class_name") or table

        nodes.append({
            "id": sys_id,
            "label": name,
            "type": node_type,
            "ip_address": attributes.get("ip_address"),
            "operational_status": attributes.get("operational_status"),
            "attributes": attributes,
            "source": "servicenow_cmdb",
        })

        sys_ids.add(sys_id)

    print(f"Retrieved and enriched {len(nodes)} CIs.")

    print("Fetching CI relationships...")

    links = []

    if sys_ids:
        ids = ",".join(sorted(sys_ids))
        relationship_query = f"parentIN{ids}^childIN{ids}"

        relationships = get_records(
            "cmdb_rel_ci",
            relationship_query,
            "sys_id,parent,child,type",
            display_value="all",
        )

        for rel in relationships:
            parent = reference_value(rel.get("parent"))
            child = reference_value(rel.get("child"))
            rel_type = normalize(rel.get("type"))

            if isinstance(rel_type, dict):
                rel_type = rel_type.get("display_value")

            if not parent or not child:
                continue

            links.append({
                "id": reference_value(rel.get("sys_id")),
                "source": parent,
                "target": child,
                "relation": rel_type,
                "relationship_type_id": (
                    rel.get("type", {}).get("value")
                    if isinstance(rel.get("type"), dict)
                    else None
                ),
                "source_system": "servicenow_cmdb",
            })

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_data = {
        "source": "ServiceNow CMDB",
        "nodes": nodes,
        "links": links,
    }

    with OUTPUT_FILE.open("w") as f:
        json.dump(output_data, f, indent=2)

    print("\nCMDB graph enrichment completed.")
    print(f"Nodes: {len(nodes)}")
    print(f"Relationships: {len(links)}")
    print(f"Output: {OUTPUT_FILE}")


if __name__ == "__main__":
    try:
        main()
    except requests.RequestException as exc:
        sys.exit(f"ServiceNow API request failed: {exc}")
