import json
from pathlib import Path

SOURCE = Path("unified-graph/unified-graph.json")
OUTPUT = Path("unified-graph/unified-graph.html")

with SOURCE.open() as f:
    graph = json.load(f)

nodes = []
edges = []

# Colors distinguish application and infrastructure context.
COLORS = {
    "application": "#3B82F6",
    "infrastructure": "#64748B",
    "concept": "#06B6D4",
    "rationale": "#EC4899",
    "bridge": "#EF4444",
    "Service": "#F59E0B",
    "Application": "#3B82F6",
    "Database Instance": "#10B981",
    "Cluster": "#8B5CF6",
    "Linux Server": "#64748B",
}

for n in graph["nodes"]:
    domain = n.get("node_domain", "")
    source_system = n.get("source_system", "")
    label = n.get("label", n["id"])

    if domain == "infrastructure":
        node_type = n.get("type", "Infrastructure")
        color = COLORS.get(node_type, COLORS["infrastructure"])
        group = node_type
        size = 24
        attributes = {
            "Node Domain": "Infrastructure / CMDB",
            "Source System": source_system,
            "Original CI ID": n.get("source_id"),
            **n.get("attributes", {}),
        }
        attributes["CI Name"] = label
        attributes["CI Class"] = node_type

    else:
        file_type = n.get("file_type", "code")
        node_type = file_type.capitalize()
        color = COLORS.get(file_type, COLORS["application"])
        group = f"Application - {node_type}"
        size = 13 if file_type == "code" else 17

        attributes = {
            "Node Domain": "Application",
            "Source System": source_system,
            "Original Graphify ID": n.get("source_id"),
        }

        # Preserve Graphify node metadata.
        attributes.update({
            key: value
            for key, value in n.items()
            if key not in {
                "id", "label", "source_id",
                "source_system", "node_domain"
            }
        })

    nodes.append({
        "id": n["id"],
        "label": label,
        "group": group,
        "domain": domain,
        "color": {
            "background": color,
            "border": color,
            "highlight": {
                "background": color,
                "border": "#FFFFFF"
            }
        },
        "attributes": attributes,
        "shape": "dot",
        "size": size,
        "font": {"color": "#1E293B", "size": 12},
        "borderWidth": 2,
    })

for e in graph["links"]:
    relation = e.get("relation", "related_to")
    is_bridge = relation == "IMPLEMENTED_BY"

    edges.append({
        "id": e["id"],
        "from": e["source"],
        "to": e["target"],
        "relation": relation,
        "title": relation,
        "label": "",
        "arrows": {"to": {"enabled": True, "scaleFactor": 0.7}},
        "color": {
            "color": COLORS["bridge"] if is_bridge else "#94A3B8",
            "highlight": "#2563EB",
        },
        "width": 3 if is_bridge else 1.2,
        "dashes": is_bridge,
        "smooth": {"enabled": True, "type": "dynamic"},
    })

# Validate before generating HTML.
node_ids = {n["id"] for n in nodes}

if len(node_ids) != len(nodes):
    raise ValueError("Duplicate node IDs detected.")

for edge in edges:
    if edge["from"] not in node_ids or edge["to"] not in node_ids:
        raise ValueError(f"Invalid edge endpoint: {edge}")

html = r"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Unified Application and Infrastructure Graph</title>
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
  min-height: 70px;
  padding: 14px 22px;
  background: white;
  border-bottom: 1px solid #e2e8f0;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 15px;
}
h2 { margin: 0 0 5px; font-size: 21px; }
.subtitle { color: #64748b; font-size: 12px; }
.stats { color: #64748b; font-size: 13px; }

main {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 350px;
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
  min-width: 210px;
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
  flex: 1;
  min-height: 300px;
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
  overflow-wrap: anywhere;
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
.attribute .key {
  font-size: 11px;
  color: #64748b;
  margin-bottom: 4px;
}
.attribute .value {
  font-size: 13px;
  overflow-wrap: anywhere;
}
.badge {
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
  header { height: auto; flex-wrap: wrap; }
}
</style>
</head>

<body>
<header>
  <div>
    <h2>Unified Application + Infrastructure Graph</h2>
    <div class="subtitle">
      Graphify application context integrated with ServiceNow CMDB
    </div>
  </div>
  <div class="stats">
    <b>NODE_COUNT</b> Nodes &nbsp; | &nbsp;
    <b>EDGE_COUNT</b> Relationships
  </div>
</header>

<main>
<section id="graph-section">
  <div class="toolbar">
    <input id="search" placeholder="Search application, function or CI...">
    <button onclick="resetGraph()">Reset view</button>
    <button onclick="network.fit({animation:true})">Fit graph</button>
  </div>

  <div id="network"></div>

  <div class="legend">
    <span class="legend-item"><i class="dot" style="background:#3B82F6"></i>Application code</span>
    <span class="legend-item"><i class="dot" style="background:#06B6D4"></i>Concept</span>
    <span class="legend-item"><i class="dot" style="background:#EC4899"></i>Rationale</span>
    <span class="legend-item"><i class="dot" style="background:#F59E0B"></i>Business service</span>
    <span class="legend-item"><i class="dot" style="background:#10B981"></i>Database</span>
    <span class="legend-item"><i class="dot" style="background:#8B5CF6"></i>Cluster</span>
    <span class="legend-item"><i class="dot" style="background:#64748B"></i>Infrastructure</span>
    <span class="legend-item"><i class="dot" style="background:#EF4444"></i>Bridge relationship</span>
  </div>
</section>

<aside id="details">
  <div class="empty">
    <div style="font-size:32px">◉</div>
    <b>Select a node to inspect its details</b>
    <p>Click an application or infrastructure node to inspect its attributes and relationships.</p>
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
      borderWidth: 2,
      shadow: true
    },
    edges: {
      smooth: {enabled: true, type: "dynamic"}
    },
    physics: {
      enabled: true,
      solver: "forceAtlas2Based",
      forceAtlas2Based: {
        gravitationalConstant: -65,
        centralGravity: 0.008,
        springLength: 130,
        springConstant: 0.06,
        damping: 0.55,
        avoidOverlap: 1
      },
      stabilization: {enabled: true, iterations: 300}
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
  network.fit({animation: {duration: 700, easingFunction: "easeInOutQuad"}});
});

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;",
    '"': "&quot;", "'": "&#39;"
  })[c]);
}

function showDetails(nodeId) {
  const node = nodes.get(nodeId);
  if (!node) return;

  const incoming = edges.get().filter(e => e.to === nodeId);
  const outgoing = edges.get().filter(e => e.from === nodeId);

  const attributes = Object.entries(node.attributes || {})
    .map(([key, value]) => `
      <div class="attribute">
        <div class="key">${escapeHtml(key)}</div>
        <div class="value">${escapeHtml(
          typeof value === "object" ? JSON.stringify(value) : String(value ?? "Not available")
        )}</div>
      </div>
    `).join("");

  function relationshipCard(edge, direction) {
    const otherId = direction === "Incoming" ? edge.from : edge.to;
    const other = nodes.get(otherId);
    if (!other) return "";

    return `
      <div class="relationship">
        <b>${escapeHtml(direction === "Incoming" ? other.label : node.label)}</b>
        <div class="rel-type">${escapeHtml(edge.relation)}</div>
        <div style="margin-top:5px">
          → ${escapeHtml(direction === "Incoming" ? node.label : other.label)}
        </div>
      </div>`;
  }

  document.getElementById("details").innerHTML = `
    <div class="panel-heading">${escapeHtml(node.label)}</div>
    <div class="muted">Unified Graph Node</div>
    <span class="badge">${escapeHtml(node.group)}</span>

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

network.on("click", params => {
  if (params.nodes.length) showDetails(params.nodes[0]);
});

document.getElementById("search").addEventListener("input", event => {
  const query = event.target.value.toLowerCase().trim();

  if (!query) {
    nodes.update(nodes.get().map(n => ({id: n.id, opacity: 1})));
    return;
  }

  const matches = nodes.get().filter(n =>
    n.label.toLowerCase().includes(query) ||
    n.group.toLowerCase().includes(query) ||
    Object.values(n.attributes || {}).some(v =>
      String(v).toLowerCase().includes(query)
    )
  );

  nodes.update(nodes.get().map(n => ({
    id: n.id,
    opacity: !matches.length || matches.some(m => m.id === n.id) ? 1 : 0.15
  })));

  if (matches.length) {
    const match = matches[0];
    network.selectNodes([match.id]);
    network.focus(match.id, {
      scale: 1.2,
      animation: {duration: 500}
    });
    showDetails(match.id);
  }
});

function resetGraph() {
  network.unselectAll();
  nodes.update(nodes.get().map(n => ({id: n.id, opacity: 1})));
  document.getElementById("search").value = "";
  document.getElementById("details").innerHTML = `
    <div class="empty">
      <div style="font-size:32px">◉</div>
      <b>Select a node to inspect its details</b>
      <p>Click any node to view its attributes and relationships.</p>
    </div>`;
  network.fit({animation: true});
}
</script>
</body>
</html>
"""

html = html.replace("NODE_COUNT", str(len(nodes)))
html = html.replace("EDGE_COUNT", str(len(edges)))
html = html.replace("NODES", json.dumps(nodes))
html = html.replace("EDGES", json.dumps(edges))

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(html)

print("Unified Graph Explorer generated successfully.")
print(f"Nodes: {len(nodes)}")
print(f"Relationships: {len(edges)}")
print(f"Output: {OUTPUT}")
