import json
from pathlib import Path

source = Path("servicenow-graph/cmdb-graph.json")
output = Path("servicenow-graph/cmdb-graph.html")

with source.open() as f:
    graph = json.load(f)

# Fixed positions create a clean, layered layout.
positions = {
    "Cmdb Demo Shop": (-650, 0),
    "cmdb-frontend-service": (-300, -220),
    "cmdb-gateway-service": (-300, 0),
    "cmdb-catalog-service": (100, -220),
    "cmdb-orders-service": (100, 100),
    "catalog-db": (500, -220),
    "orders-db": (500, 100),
    "Minikube-K8s-Cluster": (500, 400),
    "minikube-ec2-01": (900, 400),
}

colors = {
    "Service": "#f59e0b",
    "Application": "#3b82f6",
    "Database Instance": "#10b981",
    "Cluster": "#8b5cf6",
    "Linux Server": "#64748b",
}

nodes = []

for n in graph["nodes"]:
    label = n["label"]
    x, y = positions.get(label, (0, 0))
    node_type = n.get("type", "")

    nodes.append({
        "id": n["id"],
        "label": label,
        "title": f"{label}\nType: {node_type}",
        "x": x,
        "y": y,
        "fixed": {"x": True, "y": True},
        "shape": "box",
        "margin": 14,
        "widthConstraint": {"minimum": 150},
        "color": {
            "background": colors.get(node_type, "#64748b"),
            "border": "#ffffff",
            "highlight": {"background": colors.get(node_type, "#64748b"),
                          "border": "#111827"}
        },
        "font": {"color": "#ffffff", "size": 15, "bold": True}
    })

edges = []

for e in graph["links"]:
    relation = e.get("relation", "")
    short_label = (
        "Depends on" if relation.startswith("Depends on")
        else "Runs on" if relation.startswith("Runs on")
        else relation
    )

    edges.append({
        "from": e["source"],
        "to": e["target"],
        "label": short_label,
        "title": f"Relationship: {relation}\nServiceNow relationship ID: {e.get('relationship_type_id', '')}",
        "arrows": "to",
        "font": {"size": 12, "background": "#ffffff", "strokeWidth": 0},
        "color": {"color": "#64748b", "highlight": "#111827"},
        "smooth": {"enabled": True, "type": "curvedCW", "roundness": 0.12}
    })

html = """
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>ServiceNow CMDB Architecture Graph</title>
<script src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
<style>
body { margin: 0; font-family: Arial, sans-serif; background: #f8fafc; }
header { padding: 18px 28px; background: white; border-bottom: 1px solid #ddd; }
h2 { margin: 0 0 8px; }
p { margin: 0; color: #64748b; }
.legend { display: flex; gap: 22px; flex-wrap: wrap; padding: 14px 28px; background: white; }
.item { display: flex; align-items: center; gap: 8px; font-size: 13px; }
.dot { width: 12px; height: 12px; border-radius: 4px; }
#network { height: calc(100vh - 125px); background: #f8fafc; }
</style>
</head>
<body>
<header>
<h2>ServiceNow CMDB Architecture Graph</h2>
<p>Application, database and infrastructure dependencies</p>
</header>
<div class="legend">
<div class="item"><span class="dot" style="background:#f59e0b"></span>Business Service</div>
<div class="item"><span class="dot" style="background:#3b82f6"></span>Application</div>
<div class="item"><span class="dot" style="background:#10b981"></span>Database</div>
<div class="item"><span class="dot" style="background:#8b5cf6"></span>Kubernetes Cluster</div>
<div class="item"><span class="dot" style="background:#64748b"></span>Infrastructure</div>
</div>
<div id="network"></div>
<script>
const nodes = new vis.DataSet(NODES);
const edges = new vis.DataSet(EDGES);
const options = {
  physics: { enabled: false },
  interaction: { hover: true, dragNodes: false, zoomView: true,
                 dragView: true, navigationButtons: true },
  edges: { width: 2, selectionWidth: 3 }
};
const network = new vis.Network(
  document.getElementById("network"), {nodes, edges}, options
);
network.fit({ animation: true });
</script>
</body>
</html>
"""

html = html.replace("NODES", json.dumps(nodes))
html = html.replace("EDGES", json.dumps(edges))
output.write_text(html)

print(f"Updated visualization: {output}")
print(f"Nodes: {len(nodes)} | Relationships: {len(edges)}")
