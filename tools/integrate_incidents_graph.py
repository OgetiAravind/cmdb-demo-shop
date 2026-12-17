import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "tools")
import servicenow_cmdb as sn


BASE_GRAPH = Path("unified-graph/unified-graph.json")
OUTPUT_GRAPH = Path("unified-graph/unified-graph-with-incidents.json")

INCIDENT_NUMBERS = [
    "INC0010003",
    "INC0010004",
    "INC0010005",
    "INC0010006",
    "INC0010007",
    "INC0010008",
]


def load_json(path):
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    with path.open() as file:
        return json.load(file)


def reference_value(value):
    """Extract the sys_id from a ServiceNow reference field."""
    if isinstance(value, dict):
        return value.get("value") or value.get("sys_id")
    return value


def display_value(value):
    """Extract a readable value from a ServiceNow field."""
    if isinstance(value, dict):
        return value.get("display_value") or value.get("value")
    return value


def fetch_incidents():
    query = "numberIN" + ",".join(INCIDENT_NUMBERS)

    response = sn.session.get(
        sn.table_url("incident"),
        params={
            "sysparm_query": query,
            "sysparm_limit": len(INCIDENT_NUMBERS),
            "sysparm_display_value": "all",
            "sysparm_exclude_reference_link": "true",
            "sysparm_fields": (
                "sys_id,number,short_description,description,"
                "state,impact,urgency,priority,active,"
                "cmdb_ci,caller_id,assignment_group,assigned_to,"
                "business_service,opened_at,sys_updated_on"
            ),
        },
        timeout=sn.TIMEOUT,
    )

    response.raise_for_status()
    incidents = response.json().get("result", [])

    found = {str(display_value(item.get("number"))) for item in incidents}
    missing = sorted(set(INCIDENT_NUMBERS) - found)

    if missing:
        raise RuntimeError(
            "Incidents not found in ServiceNow: " + ", ".join(missing)
        )

    return incidents


def build_cmdb_index(nodes):
    """Map ServiceNow CI sys_ids to existing unified graph node IDs."""
    index = {}

    for node in nodes:
        if node.get("source_system") != "servicenow_cmdb":
            continue

        attributes = node.get("attributes", {})
        sys_id = attributes.get("sys_id") or node.get("source_id")

        if sys_id:
            index[str(sys_id)] = node

    return index


def make_incident_node(incident):
    sys_id = incident["sys_id"]

    return {
        "id": f"incident::{sys_id}",
        "label": display_value(incident.get("number")) or "Unknown Incident",
        "type": "Incident",
        "source": "servicenow_incident",
        "source_id": sys_id,
        "source_system": "servicenow_incident",
        "node_domain": "incident",
        "attributes": {
            "sys_id": sys_id,
            "number": display_value(incident.get("number")),
            "short_description": display_value(
                incident.get("short_description")
            ),
            "description": display_value(incident.get("description")),
            "state": display_value(incident.get("state")),
            "impact": display_value(incident.get("impact")),
            "urgency": display_value(incident.get("urgency")),
            "priority": display_value(incident.get("priority")),
            "active": display_value(incident.get("active")),
            "configuration_item": display_value(
                incident.get("cmdb_ci")
            ),
            "configuration_item_sys_id": reference_value(
                incident.get("cmdb_ci")
            ),
            "caller": display_value(incident.get("caller_id")),
            "assignment_group": display_value(
                incident.get("assignment_group")
            ),
            "assigned_to": display_value(incident.get("assigned_to")),
            "business_service": display_value(
                incident.get("business_service")
            ),
            "opened_at": display_value(incident.get("opened_at")),
            "sys_updated_on": display_value(
                incident.get("sys_updated_on")
            ),
            "record_origin": "ServiceNow Incident Management",
        },
    }


def integrate(base_graph, incidents):
    nodes = list(base_graph.get("nodes", []))
    links = list(base_graph.get("links", []))

    cmdb_index = build_cmdb_index(nodes)

    existing_node_ids = {node["id"] for node in nodes}
    existing_link_ids = {link["id"] for link in links}

    added_nodes = 0
    added_links = 0

    for incident in incidents:
        incident_node = make_incident_node(incident)

        incident_id = incident_node["id"]
        ci_sys_id = incident_node["attributes"][
            "configuration_item_sys_id"
        ]

        if not ci_sys_id:
            raise RuntimeError(
                f"{incident.get('number')} has no Configuration Item."
            )

        cmdb_node = cmdb_index.get(str(ci_sys_id))

        if not cmdb_node:
            raise RuntimeError(
                f"CMDB node not found for incident "
                f"{incident.get('number')}, CI sys_id={ci_sys_id}"
            )

        if incident_id not in existing_node_ids:
            nodes.append(incident_node)
            existing_node_ids.add(incident_id)
            added_nodes += 1

        link_id = f"incident-affects::{incident['sys_id']}"

        if link_id not in existing_link_ids:
            links.append({
                "id": link_id,
                "source": incident_id,
                "target": cmdb_node["id"],
                "relation": "AFFECTS",
                "source_system": "integration_layer",
                "mapping_method": "servicenow_incident_cmdb_reference",
                "mapping_confidence": "direct_reference",
            })
            existing_link_ids.add(link_id)
            added_links += 1

    # Validate node IDs and all relationship endpoints.
    node_ids = [node["id"] for node in nodes]

    if len(node_ids) != len(set(node_ids)):
        raise RuntimeError("Duplicate node IDs found.")

    known_ids = set(node_ids)

    for link in links:
        if link["source"] not in known_ids:
            raise RuntimeError(
                f"Invalid relationship source: {link['id']}"
            )
        if link["target"] not in known_ids:
            raise RuntimeError(
                f"Invalid relationship target: {link['id']}"
            )

    result = {
        **base_graph,
        "name": "Unified Application, Infrastructure and Incident Graph",
        "version": "1.1",
        "sources": {
            **base_graph.get("sources", {}),
            "incidents": "ServiceNow Incident Management REST API",
        },
        "statistics": {
            **base_graph.get("statistics", {}),
            "incident_nodes": len(incidents),
            "incident_relationships": len(incidents),
            "total_nodes": len(nodes),
            "total_relationships": len(links),
        },
        "nodes": nodes,
        "links": links,
    }

    return result, added_nodes, added_links


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)

    # Write to a temporary file first, then replace the output.
    fd, temporary_path = tempfile.mkstemp(
        dir=str(path.parent),
        suffix=".tmp",
    )

    try:
        with os.fdopen(fd, "w") as file:
            json.dump(data, file, indent=2)

        os.replace(temporary_path, path)

    except Exception:
        if os.path.exists(temporary_path):
            os.remove(temporary_path)
        raise


def main():
    parser = argparse.ArgumentParser(
        description="Integrate ServiceNow incidents into the unified graph"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and preview without writing the output graph",
    )
    args = parser.parse_args()

    sn.require_config()

    print("\nServiceNow Incident Graph Integration")
    print("--------------------------------------")

    base_graph = load_json(BASE_GRAPH)

    print(
        f"Base graph: {len(base_graph.get('nodes', []))} nodes, "
        f"{len(base_graph.get('links', []))} relationships"
    )

    print("\nFetching incidents from ServiceNow...")
    incidents = fetch_incidents()

    for incident in incidents:
        print(
            f"[FOUND] {display_value(incident.get('number'))} - "
            f"{display_value(incident.get('short_description'))}"
        )

    result, added_nodes, added_links = integrate(
        base_graph, incidents
    )

    print("\nValidation successful.")
    print(f"Incident records retrieved: {len(incidents)}")
    print(f"New incident nodes: {added_nodes}")
    print(f"New AFFECTS relationships: {added_links}")
    print(f"Total graph nodes: {len(result['nodes'])}")
    print(f"Total graph relationships: {len(result['links'])}")

    if args.dry_run:
        print("\nDRY RUN: Output file was not modified.")
        return

    write_json(OUTPUT_GRAPH, result)

    print("\nIncident-enriched unified graph created.")
    print(f"Output: {OUTPUT_GRAPH}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\n[ERROR] {error}", file=sys.stderr)
        sys.exit(1)
