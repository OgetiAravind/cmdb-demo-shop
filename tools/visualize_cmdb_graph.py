import json
from pathlib import Path

source = Path("servicenow-graph/cmdb-graph.json")
output = Path("servicenow-graph/cmdb-graph.html")

with source.open() as f:
    graph = json.load(f)

colors = {
    "Service": "#F59E0B",
    "Application": "#2563EB",
    "Database Instance": "#059669",
    "Cluster": "#7C3AED",
    "Linux Server": "#475569",
}

nodes = []
for n in graph["nodes"]:
    node_type = n.get("type", "")
    color = colors.get(node_type, "#64748B")

    nodes.append({
        "id": n["id"],
        "label": n["label"],
        "title": f'{n["label"]}\nType: {node_type}',
        "shape": "box",
        "margin": 18,
        "widthConstraint": {"minimum": 180},
        "color": {
            "background": color,
            "border": color,
            "highlight": {"background": color, "border": "#111827"}
        },
        "font": {"color": "white", "size": 16, "bold": True},
        "borderWidth": 1
    })

edges = []
for e in graph["links"]:
    edges.append({
        "from": e["source"],
        "to": e["target"],
        "arrows": {"to": {"enabled": True, "scaleFactor": 0.8}},
        "label": "",
        "title": (
            f'Relationship: {e["relation"]}\n'
            f'ID: {e.get("id", {}).get("value", "")}'
        ),
        "color": {"color": "#94A3B8", "hover": "#0F172A"},
        "width": 2,
        "smooth": {"enabled": True, "type": "cubicBezier",
                   "roundness": 0.25}
    })

html = """
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ServiceNow CMDB Dependency Graph</title>
<script src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
<style>
body { margin:0; font-family:Arial,sans-serif; background:#f8fafc; }
header { padding:22px 30px; background:white; border-bottom:1px solid #ddd; }
h1 { margin:0 0 7px; font-size:24px; }
p { margin:0; color:#64748b; }
.stats, .legend { display:flex; gap:22px; flex-wrap:wrap;
  padding:14px 30px; background:white; border-bottom:1px solid #ddd; }
.stats span, .legend span { font-size:13px; }
.dot { display:inline-block; width:11px; height:11px;
  border-radius:3px; margin-right:6px; }
#network { height:calc(100vh - 170px); min-height:600px; }
footer { padding:10px 30px; color:#64748b; background:white; font-size:12px; }
</style>
</head>
<body>
<header>
<h1>ServiceNow CMDB Dependency Graph</h1>
<p>Application and infrastructure relationship visualization</p>
</header>
<div class="stats">
<span>Configuration Items: <b>9</b></span>
<span>Relationships: <b>14</b></span>
<span>Source: <b>ServiceNow CMDB</b></span>
</div>
<div class="legend">
<span><i class="dot" style="background:#F59E0B"></i>Business Service</span>
<span><i class="dot" style="background:#2563EB"></i>Application</span>
<span><i class="dot" style="background:#059669"></i>Database</span>
<span><i class="dot" style="background:#7C3AED"></i>Kubernetes</span>
<span><i class="dot" style="background:#475569"></i>Infrastructure</span>
</div>
<div id="network"></div>
<footer>Hover over a connection to inspect its ServiceNow relationship.
Use mouse wheel to zoom and drag to pan.</footer>
<script>
const nodes = new vis.DataSet(NODES);
const edges = new vis.DataSet(EDGES);

const network = new vis.Network(
  document.getElementById("network"),
  {nodes, edges},
  {
    layout: {
      hierarchical: {
        enabled: true,
        direction: "LR",
        sortMethod: "directed",
        levelSeparation: 300,
        nodeSpacing: 190,
        treeSpacing: 250,
        blockShifting: true,
        edgeMinimization: true,
        parentCentralization: true
      }
    },
    physics: {enabled: false},
    interaction: {
      hover: true,
      dragNodes: false,
      dragView: true,
      zoomView: true,
      navigationButtons: true
    },
    edges: {selectionWidth: 2}
  }
);
network.fit({animation: true});
</script>
</body>
</html>
"""

html = html.replace("NODES", json.dumps(nodes))
html = html.replace("EDGES", json.dumps(edges))
output.write_text(html)

print("Hierarchical CMDB visualization generated.")
print(f"Nodes: {len(nodes)} | Relationships: {len(edges)}")
print(f"Output: {output}")
