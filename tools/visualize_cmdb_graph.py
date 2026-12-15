import json
from pathlib import Path

source = Path("servicenow-graph/cmdb-graph.json")
output = Path("servicenow-graph/cmdb-graph.html")

with source.open() as f:
    graph = json.load(f)

nodes = []

for n in graph["nodes"]:
    node_type = n.get("type", "")
    colors = {
        "Service": "#F59E0B",
        "Application": "#3B82F6",
        "Database Instance": "#10B981",
        "Cluster": "#8B5CF6",
        "Linux Server": "#64748B"
    }

    attrs = {
        "CI Name": n.get("label"),
        "CI Class": node_type,
        "Sys ID": n.get("id"),
        "IP Address": n.get("ip_address") or "Not available",
        "Operational Status": n.get("operational_status") or "Not available",
        "Source": n.get("source", "ServiceNow CMDB")
    }

    nodes.append({
        "id": n["id"],
        "label": n["label"],
        "group": node_type,
        "color": {
            "background": colors.get(node_type, "#64748B"),
            "border": colors.get(node_type, "#64748B"),
            "highlight": {
                "background": colors.get(node_type, "#64748B"),
                "border": "#FFFFFF"
            }
        },
        "attributes": attrs,
        "shape": "dot",
        "size": 25,
        "font": {"color": "#1E293B", "size": 14},
        "borderWidth": 2
    })

edges = []

for e in graph["links"]:
    relation = e.get("relation", "")
    edges.append({
        "id": e["id"]["value"] if isinstance(e.get("id"), dict) else e.get("id"),
        "from": e["source"],
        "to": e["target"],
        "relation": relation,
        "title": relation,
        "label": "",
        "arrows": {"to": {"enabled": True, "scaleFactor": 0.8}},
        "color": {"color": "#94A3B8", "highlight": "#2563EB"},
        "width": 1.8,
        "smooth": {"enabled": True, "type": "dynamic"}
    })

html = r"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ServiceNow CMDB Graph Explorer</title>
<script src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
<style>
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: Arial, sans-serif;
  background: #f8fafc;
  color: #1e293b;
}
header {
  height: 70px;
  padding: 15px 24px;
  background: white;
  border-bottom: 1px solid #e2e8f0;
  display: flex;
  justify-content: space-between;
  align-items: center;
}
h2 { margin: 0 0 5px; font-size: 21px; }
.subtitle { color: #64748b; font-size: 12px; }
.stats { color: #64748b; font-size: 13px; }
main {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 340px;
  height: calc(100vh - 70px);
  min-height: 0;
  overflow: hidden;
}
#graph-section {
  min-width: 0;
  min-height: 0;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  background: white;
  border-bottom: 1px solid #e2e8f0;
  flex-wrap: wrap;
}
input {
  padding: 9px 12px;
  border: 1px solid #cbd5e1;
  border-radius: 7px;
  min-width: 180px;
  outline: none;
}
button {
  border: 1px solid #cbd5e1;
  background: white;
  border-radius: 7px;
  padding: 9px 12px;
  cursor: pointer;
  color: #334155;
}
button:hover { background: #eff6ff; }
#network {
  flex: 0 0 auto;
  height: calc(100vh - 210px);
  min-height: 350px;
  max-height: calc(100vh - 210px);
  width: 100%;
  position: relative;
  overflow: hidden;
  background: #f8fafc;
}
#details {
  background: white;
  border-left: 1px solid #e2e8f0;
  overflow-y: auto;
  padding: 22px 18px;
}
.panel-heading {
  font-size: 17px;
  font-weight: bold;
  margin-bottom: 7px;
}
.muted { color: #64748b; font-size: 12px; }
.section-title {
  font-size: 12px;
  font-weight: bold;
  text-transform: uppercase;
  letter-spacing: .6px;
  color: #64748b;
  margin: 24px 0 10px;
}
.attribute {
  padding: 10px 0;
  border-bottom: 1px solid #f1f5f9;
}
.attribute .key { font-size: 11px; color: #64748b; margin-bottom: 4px; }
.attribute .value { font-size: 13px; overflow-wrap: anywhere; }
.ci-badge {
  display: inline-block;
  padding: 5px 9px;
  border-radius: 20px;
  background: #eff6ff;
  color: #1d4ed8;
  font-size: 11px;
  margin-top: 8px;
}
.relationship {
  padding: 10px;
  margin: 7px 0;
  border: 1px solid #e2e8f0;
  border-radius: 7px;
  font-size: 12px;
  overflow-wrap: anywhere;
}
.rel-type { color: #64748b; font-size: 11px; margin-top: 5px; }
.empty {
  text-align: center;
  padding: 65px 15px;
  color: #64748b;
  font-size: 13px;
  line-height: 1.7;
}
.legend {
  display: flex;
  gap: 13px;
  flex-wrap: wrap;
  padding: 10px 16px;
  background: white;
  border-top: 1px solid #e2e8f0;
}
.legend-item { font-size: 11px; color: #475569; }
.dot {
  display: inline-block;
  width: 9px;
  height: 9px;
  border-radius: 50%;
  margin-right: 5px;
}
@media(max-width: 800px) {
  main { grid-template-columns: 1fr; grid-template-rows: 60% 40%; }
  #details { border-left: 0; border-top: 1px solid #e2e8f0; }
  header { height: auto; }
}
</style>
</head>
<body>
<header>
  <div>
    <h2>ServiceNow CMDB Graph Explorer</h2>
    <div class="subtitle">Interactive configuration item and relationship explorer</div>
  </div>
  <div class="stats">
    <b>9</b> Configuration Items &nbsp; | &nbsp; <b>14</b> Relationships
  </div>
</header>

<main>
  <section id="graph-section">
    <div class="toolbar">
      <input id="search" placeholder="Search configuration item...">
      <button onclick="resetGraph()">Reset view</button>
      <button onclick="network.fit({animation:true})">Fit graph</button>
    </div>
    <div id="network"></div>
    <div class="legend">
      <span class="legend-item"><i class="dot" style="background:#F59E0B"></i>Service</span>
      <span class="legend-item"><i class="dot" style="background:#3B82F6"></i>Application</span>
      <span class="legend-item"><i class="dot" style="background:#10B981"></i>Database</span>
      <span class="legend-item"><i class="dot" style="background:#8B5CF6"></i>Cluster</span>
      <span class="legend-item"><i class="dot" style="background:#64748B"></i>Infrastructure</span>
    </div>
  </section>

  <aside id="details">
    <div class="empty">
      <div style="font-size:32px">◉</div>
      <b>Select a node to inspect its details</b>
      <p>Click any configuration item in the graph to view its attributes and relationships.</p>
    </div>
  </aside>
</main>

<script>
const nodeData = NODES;
const edgeData = EDGES;

const nodes = new vis.DataSet(nodeData);
const edges = new vis.DataSet(edgeData);

const network = new vis.Network(
  document.getElementById("network"),
  {nodes, edges},
  {
    nodes: {
      shape: "dot",
      size: 25,
      borderWidth: 2,
      shadow: true
    },
    edges: {
      width: 1.8,
      smooth: {enabled: true, type: "dynamic"}
    },
    physics: {
      enabled: true,
      solver: "forceAtlas2Based",
      forceAtlas2Based: {
        gravitationalConstant: -65,
        centralGravity: 0.008,
        springLength: 190,
        springConstant: 0.07,
        damping: 0.5,
        avoidOverlap: 1
      },
      stabilization: {enabled: true, iterations: 250}
    },
    interaction: {
      hover: true,
      tooltipDelay: 150,
      navigationButtons: true,
      keyboard: true
    }
  }
);

network.once("stabilizationIterationsDone", () => {
  network.setOptions({physics: {enabled: false}});
  network.fit({animation: {duration: 500, easingFunction: "easeInOutQuad"}});
});

function showDetails(nodeId) {
  const node = nodes.get(nodeId);
  if (!node) return;

  const incoming = edges.get().filter(e => e.to === nodeId);
  const outgoing = edges.get().filter(e => e.from === nodeId);

  const attributes = Object.entries(node.attributes || {})
    .map(([key, value]) => `
      <div class="attribute">
        <div class="key">${escapeHtml(key)}</div>
        <div class="value">${escapeHtml(String(value ?? "Not available"))}</div>
      </div>
    `).join("");

  function relationshipCard(edge, direction) {
    const otherId = direction === "Incoming" ? edge.from : edge.to;
    const other = nodes.get(otherId);
    return `
      <div class="relationship">
        <b>${escapeHtml(direction === "Incoming" ? other.label : node.label)}</b>
        <div class="rel-type">${escapeHtml(edge.relation)}</div>
        <div style="margin-top:5px">→ ${escapeHtml(direction === "Incoming" ? node.label : other.label)}</div>
      </div>`;
  }

  document.getElementById("details").innerHTML = `
    <div class="panel-heading">${escapeHtml(node.label)}</div>
    <div class="muted">Configuration Item Details</div>
    <span class="ci-badge">${escapeHtml(node.group)}</span>

    <div class="section-title">Attributes</div>
    ${attributes}

    <div class="section-title">Incoming relationships (${incoming.length})</div>
    ${incoming.length ? incoming.map(e => relationshipCard(e, "Incoming")).join("") :
      '<div class="muted">No incoming relationships</div>'}

    <div class="section-title">Outgoing relationships (${outgoing.length})</div>
    ${outgoing.length ? outgoing.map(e => relationshipCard(e, "Outgoing")).join("") :
      '<div class="muted">No outgoing relationships</div>'}
  `;

  network.selectNodes([nodeId]);
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;",
    '"': "&quot;", "'": "&#39;"
  })[c]);
}

network.on("click", params => {
  if (params.nodes.length) showDetails(params.nodes[0]);
});

document.getElementById("search").addEventListener("input", event => {
  const query = event.target.value.toLowerCase().trim();
  if (!query) {
    nodes.update(nodes.get().map(n => ({
      id: n.id, opacity: 1
    })));
    return;
  }

  const matches = nodes.get().filter(n =>
    n.label.toLowerCase().includes(query)
  );

  if (matches.length) {
    const match = matches[0];
    network.selectNodes([match.id]);
    network.focus(match.id, {
      scale: 1.3,
      animation: {duration: 500}
    });
    showDetails(match.id);
  }
});

function resetGraph() {
  network.unselectAll();
  document.getElementById("search").value = "";
  document.getElementById("details").innerHTML = `
    <div class="empty">
      <div style="font-size:32px">◉</div>
      <b>Select a node to inspect its details</b>
      <p>Click any configuration item in the graph to view its attributes and relationships.</p>
    </div>`;
  network.fit({animation: true});
}
</script>
</body>
</html>
"""

html = html.replace("NODES", json.dumps(nodes))
html = html.replace("EDGES", json.dumps(edges))
output.write_text(html)

print("CMDB Graph Explorer generated successfully.")
print(f"Nodes: {len(nodes)}")
print(f"Relationships: {len(edges)}")
print(f"Output: {output}")
