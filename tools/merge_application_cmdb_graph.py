import json
from pathlib import Path
from datetime import datetime, timezone

APP_FILE = Path("graphify-app-only/graphify-out/graph.json")
CMDB_FILE = Path("servicenow-graph/cmdb-graph.json")
OUTPUT_FILE = Path("unified-graph/unified-graph.json")

# ServiceNow CI name -> Graphify application file node ID
APPLICATION_MAPPING = {
    "cmdb-frontend-service": "frontend_app",
    "cmdb-gateway-service": "gateway_app",
    "cmdb-catalog-service": "catalog_app",
    "cmdb-orders-service": "orders_app",
}


def load_json(path):
    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")
    with path.open() as file:
        return json.load(file)


def main():
    print("Loading Graphify application graph...")
    app_graph = load_json(APP_FILE)

    print("Loading ServiceNow CMDB graph...")
    cmdb_graph = load_json(CMDB_FILE)

    app_nodes = app_graph.get("nodes", [])
    app_links = app_graph.get("links", [])
    cmdb_nodes = cmdb_graph.get("nodes", [])
    cmdb_links = cmdb_graph.get("links", [])

    # Preserve original node data while namespacing identifiers.
    unified_nodes = []
    app_id_map = {}
    cmdb_id_map = {}

    for node in app_nodes:
        original_id = str(node["id"])
        unified_id = f"app::{original_id}"
        app_id_map[original_id] = unified_id

        unified_nodes.append({
            **node,
            "id": unified_id,
            "source_id": original_id,
            "source_system": "graphify",
            "node_domain": "application",
        })

    for node in cmdb_nodes:
        original_id = str(node["id"])
        unified_id = f"cmdb::{original_id}"
        cmdb_id_map[original_id] = unified_id

        unified_nodes.append({
            **node,
            "id": unified_id,
            "source_id": original_id,
            "source_system": "servicenow_cmdb",
            "node_domain": "infrastructure",
        })

    # Preserve all original Graphify relationships.
    unified_links = []

    for index, link in enumerate(app_links):
        source = str(link["source"])
        target = str(link["target"])

        if source not in app_id_map or target not in app_id_map:
            raise ValueError(f"Invalid Graphify relationship: {link}")

        unified_links.append({
            **link,
            "id": f"app-link::{link.get('id', index)}",
            "source": app_id_map[source],
            "target": app_id_map[target],
            "source_system": "graphify",
        })

    # Preserve all original ServiceNow relationships.
    for index, link in enumerate(cmdb_links):
        source = str(link["source"])
        target = str(link["target"])

        if source not in cmdb_id_map or target not in cmdb_id_map:
            raise ValueError(f"Invalid CMDB relationship: {link}")

        unified_links.append({
            **link,
            "id": f"cmdb-link::{link.get('id', index)}",
            "source": cmdb_id_map[source],
            "target": cmdb_id_map[target],
            "source_system": "servicenow_cmdb",
        })

    # Create explicit application-to-infrastructure bridge relationships.
    cmdb_by_name = {
        node.get("label"): node
        for node in cmdb_nodes
    }

    app_by_id = {
        node.get("id"): node
        for node in app_nodes
    }

    bridge_count = 0

    for ci_name, app_node_id in APPLICATION_MAPPING.items():
        ci = cmdb_by_name.get(ci_name)
        app_node = app_by_id.get(app_node_id)

        if not ci:
            raise ValueError(f"CMDB CI not found: {ci_name}")

        if not app_node:
            raise ValueError(f"Graphify node not found: {app_node_id}")

        unified_links.append({
            "id": f"bridge::{ci_name}",
            "source": cmdb_id_map[str(ci["id"])],
            "target": app_id_map[str(app_node["id"])],
            "relation": "IMPLEMENTED_BY",
            "source_system": "integration_layer",
            "mapping_method": "explicit_mapping",
            "mapping_confidence": "confirmed_by_configuration",
        })

        bridge_count += 1

    # Validate unique node IDs and relationship endpoints.
    node_ids = [node["id"] for node in unified_nodes]

    if len(node_ids) != len(set(node_ids)):
        raise ValueError("Duplicate node IDs found in unified graph.")

    known_ids = set(node_ids)

    invalid_links = [
        link for link in unified_links
        if link["source"] not in known_ids
        or link["target"] not in known_ids
    ]

    if invalid_links:
        raise ValueError(
            f"Unified graph has {len(invalid_links)} invalid relationships."
        )

    result = {
        "name": "Unified Application and Infrastructure Graph",
        "version": "1.0",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "sources": {
            "application": str(APP_FILE),
            "infrastructure": str(CMDB_FILE),
        },
        "mapping_method": "explicit_application_file_to_cmdb_ci_mapping",
        "statistics": {
            "application_nodes": len(app_nodes),
            "application_relationships": len(app_links),
            "cmdb_nodes": len(cmdb_nodes),
            "cmdb_relationships": len(cmdb_links),
            "bridge_relationships": bridge_count,
            "total_nodes": len(unified_nodes),
            "total_relationships": len(unified_links),
        },
        "nodes": unified_nodes,
        "links": unified_links,
    }

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w") as file:
        json.dump(result, file, indent=2)

    print("\nUnified graph created successfully.")
    print(json.dumps(result["statistics"], indent=2))
    print(f"\nOutput: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
