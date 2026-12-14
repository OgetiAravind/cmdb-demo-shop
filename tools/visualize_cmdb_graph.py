import json
from pathlib import Path

source = Path("servicenow-graph/cmdb-graph.json")
output = Path("servicenow-graph/cmdb-graph.html")

with source.open() as f:
    graph = json.load(f)

nodes = []
for n in graph["nodes"]:
    t = n.get("type", "")
    color = (
        "#f59e0b" if "Service" in t else
        "#3b82f6" if "Application" in t else
        "#10b981" if "Database" in t else
        "#8b5cf6" if "Cluster" in t else
        "#64748b"
    )
    nodes.append({
        "id": n["id"],
        "label": n["label"],
        "title": f'{n["label"]}\nType: {t}',
        "color": color,
        "shape": "dot",
        "size": 24
    })

edges = []
for e in graph["links"]:
    edges.append({
        "from": e["source"],
        "to": e["target"],
        "label": e["relation"],
        "arrows": "to",
        "font": {"size": 11, "align": "middle"},
        "smooth": {"type": "dynamic"}
    })

html = """
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>ServiceNow CMDB Graph</title>
<script src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
<style>
body { font-family: Arial; margin: 0; }
h2 { padding-left: 20px; }
#network { height: 85vh; border-top: 1px solid #ddd; }
.legend { padding: 10px 20px; }
</style>
</head>
<body>
<h2>ServiceNow CMDB Graph</h2>
<div class="legend">
🟠 Service &nbsp; 🔵 Application &nbsp; 🟢 Database
&nbsp; 🟣 Cluster &nbsp; ⚫ Infrastructure
</div>
<div id="network"></div>
<script>
const nodes = new vis.DataSet(NODES);
const edges = new vis.DataSet(EDGES);
const container = document.getElementById("network");
const data = {nodes, edges};
const options = {
  physics: { stabilization: { iterations: 200 } },
  interaction: { hover: true, navigationButtons: true },
  edges: { color: "#64748b", font: { background: "white" } }
};
new vis.Network(container, data, options);
</script>
</body>
</html>
"""

html = html.replace("NODES", json.dumps(nodes))
html = html.replace("EDGES", json.dumps(edges))
output.write_text(html)

print(f"Visualization created: {output}")
print(f"Nodes: {len(nodes)} | Relationships: {len(edges)}")
