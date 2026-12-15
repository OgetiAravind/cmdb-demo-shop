import json
from pathlib import Path

source = Path("servicenow-graph/cmdb-graph.json")
output = Path("servicenow-graph/cmdb-graph.html")

with source.open() as f:
    graph = json.load(f)

# Wide, layered layout. These positions affect appearance only.
positions = {
    "Cmdb Demo Shop": (-1100, 0),

    "cmdb-frontend-service": (-450, -330),
    "cmdb-gateway-service": (-450, -110),
    "cmdb-catalog-service": (-450, 110),
    "cmdb-orders-service": (-450, 330),

    "catalog-db": (300, -160),
    "orders-db": (300, 220),

    "Minikube-K8s-Cluster": (1000, 30),
    "minikube-ec2-01": (1650, 30),
}

styles = {
    "Service": ("#F59E0B", "Business Service"),
    "Application": ("#2563EB", "Application"),
    "Database Instance": ("#059669", "Database"),
    "Cluster": ("#7C3AED", "Kubernetes Cluster"),
    "Linux Server": ("#475569", "Infrastructure"),
}

nodes = []

for n in graph["nodes"]:
    label = n["label"]
    node_type = n.get("type", "")
    x, y = positions.get(label, (0, 0))
    color, category = styles.get(node_type, ("#64748B", node_type))

    nodes.append({
        "id": n["id"],
        "label": label,
        "title": f"{label}\nCategory: {category}\nCMDB type: {node_type}",
        "x": x,
        "y": y,
        "fixed": {"x": True, "y": True},
        "shape": "box",
        "margin": 18,
        "widthConstraint": {"minimum": 190},
        "borderWidth": 2,
        "color": {
            "background": color,
            "border": color,
            "highlight": {"background": color, "border": "#111827"}
        },
        "font": {
            "color": "#FFFFFF",
            "size": 17,
            "bold": True
        }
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
        "label": "",
        "title": (
            f"{relation}\n"
            f"Relationship ID: {e.get('id', {}).get('value', '')}\n"
            f"Type ID: {e.get('relationship_type_id', '')}"
        ),
        "arrows": {"to": {"enabled": True, "scaleFactor": 0.8}},
        "width": 2,
        "color": {
            "color": "#94A3B8",
            "highlight": "#0F172A",
            "hover": "#334155"
        },
        "smooth": {
            "enabled": True,
            "type": "curvedCW",
            "roundness": 0.12
        }
    })

html = """
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ServiceNow CMDB - Dependency Architecture</title>
<script src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
<style>
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: Arial, sans-serif;
  color: #0f172a;
  background: #f8fafc;
}
header {
  background: white;
  padding: 22px 30px 16px;
  border-bottom: 1px solid #e2e8f0;
}
h1 { margin: 0 0 7px; font-size: 25px; }
.subtitle { color: #64748b; font-size: 14px; }
.summary {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  padding: 14px 30px;
  background: white;
  border-bottom: 1px solid #e2e8f0;
}
.stat {
  background: #f1f5f9;
  padding: 8px 14px;
  border-radius: 7px;
  font-size: 13px;
}
.legend {
  display: flex;
  flex-wrap: wrap;
  gap: 22px;
  padding: 15px 30px;
  background: white;
}
.legend-item { display: flex; align-items: center; gap: 8px; font-size: 13px; }
.dot { width: 12px; height: 12px; border-radius: 3px; }
#network {
  height: calc(100vh - 175px);
  min-height: 620px;
  width: 100%;
  background: #f8fafc;
}
footer {
  padding: 10px 30px;
  font-size: 12px;
  color: #64748b;
  background: white;
  border-top: 1px solid #e2e8f0;
}
</style>
</head>
<body>
<header>
  <h1>ServiceNow CMDB Dependency Architecture</h1>
  <div class="subtitle">Application, database and infrastructure relationships</div>
</header>
<div class="summary">
  <div class="stat">Configuration Items: <b>9</b></div>
  <div class="stat">Relationships: <b>14</b></div>
  <div class="stat">Source: <b>ServiceNow CMDB</b></div>
</div>
<div class="legend">
  <div class="legend-item"><span class="dot" style="background:#F59E0B"></span>Business Service</div>
  <div class="legend-item"><span class="dot" style="background:#2563EB"></span>Application</div>
  <div class="legend-item"><span class="dot" style="background:#059669"></span>Database</div>
  <div class="legend-item"><span class="dot" style="background:#7C3AED"></span>Kubernetes Cluster</div>
  <div class="legend-item"><span class="dot" style="background:#475569"></span>Infrastructure</div>
</div>
<div id="network"></div>
<footer>
  Hover over a connection to inspect its ServiceNow relationship.
  Drag to pan; use the mouse wheel to zoom.
</footer>
<script>
const nodes = new vis.DataSet(NODES);
const edges = new vis.DataSet(EDGES);

const network = new vis.Network(
  document.getElementById("network"),
  { nodes, edges },
  {
    physics: { enabled: false },
    layout: { improvedLayout: false },
    interaction: {
      hover: true,
      dragNodes: false,
      dragView: true,
      zoomView: true,
      navigationButtons: true,
      keyboard: true
    },
    nodes: { shadow: true },
    edges: { selectionWidth: 2 }
  }
);

network.moveTo({
  position: { x: 250, y: 0 },
  scale: 0.62,
  animation: false
});
</script>
</body>
</html>
"""

html = html.replace("NODES", json.dumps(nodes))
html = html.replace("EDGES", json.dumps(edges))
output.write_text(html)

print("CMDB visualization updated.")
print(f"Nodes: {len(nodes)}")
print(f"Relationships: {len(edges)}")
print(f"Output: {output}")
