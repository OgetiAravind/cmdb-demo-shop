import json
from pathlib import Path

SOURCE = Path("unified-graph/unified-graph.json")
OUTPUT = Path("unified-graph/unified-graph.html")

with SOURCE.open() as f:
    graph = json.load(f)

nodes = []
edges = []

COLORS = {
    "Service": "#F59E0B",
    "Application": "#3B82F6",
    "Database Instance": "#10B981",
    "Cluster": "#8B5CF6",
    "Linux Server": "#64748B",
    "code": "#2563EB",
    "concept": "#06B6D4",
    "rationale": "#EC4899",
}

# Build display nodes.
for n in graph["nodes"]:
    domain = n.get("node_domain", "")
    label = n.get("label", n["id"])

    if domain == "infrastructure":
        node_type = n.get("type", "Infrastructure")
        color = COLORS.get(node_type, "#64748B")
        group = node_type
        layer = "Infrastructure"

        attributes = {
            "Layer": layer,
            "CI Name": label,
            "CI Class": node_type,
            "Source System": n.get("source_system"),
            "Original CI ID": n.get("source_id"),
            **n.get("attributes", {}),
        }

        # Infrastructure nodes get larger, recognizable shapes.
        shape = "box"
        size = 28

    else:
        file_type = n.get("file_type", "code")
        color = COLORS.get(file_type, "#2563EB")
        group = file_type.capitalize()
        layer = "Application"

        attributes = {
            "Layer": layer,
            "Source System": n.get("source_system"),
            "Original Graphify ID": n.get("source_id"),
        }

        attributes.update({
            k: v for k, v in n.items()
            if k not in {
                "id", "label", "source_id",
                "source_system", "node_domain"
            }
        })

        shape = "dot"
        size = 13 if file_type == "code" else 18

    nodes.append({
        "id": n["id"],
        "label": label,
        "group": group,
        "layer": layer,
        "shape": shape,
        "size": size,
        "color": {
            "background": color,
            "border": color,
            "highlight": {
                "background": color,
                "border": "#111827"
            }
        },
        "font": {
            "color": "#1E293B",
            "size": 13,
            "face": "Arial"
        },
        "borderWidth": 2,
        "attributes": attributes,
    })

# Build relationships.
for e in graph["links"]:
    relation = e.get("relation", "related_to")
    is_bridge = relation == "IMPLEMENTED_BY"
    is_cmdb = e.get("source_system") == "servicenow_cmdb"

    edges.append({
        "id": e["id"],
        "from": e["source"],
        "to": e["target"],
        "relation": relation,
        "layer": (
            "Integration" if is_bridge
            else "Infrastructure" if is_cmdb
            else "Application"
        ),
        "label": relation if is_bridge else "",
        "title": relation,
        "arrows": {"to": {"enabled": True}},
        "color": (
            "#DC2626" if is_bridge
            else "#8B5CF6" if is_cmdb
            else "#94A3B8"
        ),
        "width": 3 if is_bridge else 1.4,
        "dashes": is_bridge,
        "smooth": {"enabled": True, "type": "dynamic"},
    })

# Validate graph integrity.
node_ids = {n["id"] for n in nodes}

if len(node_ids) != len(nodes):
    raise ValueError("Duplicate node IDs found")

for edge in edges:
    if edge["from"] not in node_ids or edge["to"] not in node_ids:
        raise ValueError(f"Invalid edge: {edge}")

html = r"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Unified Application and Infrastructure Explorer</title>
<script src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>

<style>
* { box-sizing: border-box; }

body {
  margin: 0;
  font-family: Arial, sans-serif;
  background: #f1f5f9;
  color: #1e293b;
}

header {
  padding: 18px 24px;
  background: #0f172a;
  color: white;
}

header h2 { margin: 0 0 6px; }
header p { margin: 0; color: #cbd5e1; font-size: 13px; }

.stats {
  margin-top: 12px;
  color: #cbd5e1;
  font-size: 13px;
}

.toolbar {
  padding: 13px 18px;
  display: flex;
  flex-wrap: wrap;
  gap: 9px;
  background: white;
  border-bottom: 1px solid #e2e8f0;
}

input, button, select {
  padding: 9px 12px;
  border: 1px solid #cbd5e1;
  border-radius: 7px;
  background: white;
}

button { cursor: pointer; }
button:hover { background: #eff6ff; }

main {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 340px;
  height: calc(100vh - 145px);
  min-height: 500px;
}

#network {
  height: 100%;
  min-width: 0;
  background: #f8fafc;
}

#details {
  padding: 20px;
  overflow-y: auto;
  background: white;
  border-left: 1px solid #e2e8f0;
}

.panel-title {
  font-size: 18px;
  font-weight: bold;
  overflow-wrap: anywhere;
}

.muted {
  color: #64748b;
  font-size: 12px;
  margin-top: 6px;
}

.section-title {
  font-size: 12px;
  font-weight: bold;
  text-transform: uppercase;
  color: #64748b;
  margin: 23px 0 9px;
}

.attribute {
  padding: 9px 0;
  border-bottom: 1px solid #e2e8f0;
  overflow-wrap: anywhere;
}

.attribute .key {
  font-size: 11px;
  color: #64748b;
}

.attribute .value {
  font-size: 13px;
  margin-top: 4px;
}

.card {
  padding: 10px;
  margin: 7px 0;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 7px;
  font-size: 12px;
  overflow-wrap: anywhere;
}

.legend {
  display: flex;
  flex-wrap: wrap;
  gap: 13px;
  padding: 12px 18px;
  background: white;
  border-top: 1px solid #e2e8f0;
}

.legend span { font-size: 11px; color: #475569; }

.dot {
  display: inline-block;
  height: 10px;
  width: 10px;
  border-radius: 50%;
  margin-right: 5px;
}

.empty {
  padding: 35px 10px;
  text-align: center;
  color: #64748b;
  line-height: 1.6;
}

@media(max-width: 850px) {
  main {
    grid-template-columns: 1fr;
    grid-template-rows: 65% 35%;
  }

  #details {
    border-left: 0;
    border-top: 1px solid #e2e8f0;
  }
}
</style>
</head>

<body>

<header>
  <h2>Unified Application + Infrastructure Graph</h2>
  <p>Graphify Application Context + ServiceNow CMDB + Integration Layer</p>
  <div class="stats">
    <b>NODE_COUNT</b> Nodes |
    <b>EDGE_COUNT</b> Relationships |
    <span id="visible-count"></span>
  </div>
</header>

<div class="toolbar">
  <input id="search" placeholder="Search nodes...">

  <select id="layer-filter">
    <option value="All">All layers</option>
    <option value="Application">Application</option>
    <option value="Infrastructure">Infrastructure</option>
    <option value="Integration">Integration</option>
  </select>

  <button onclick="resetGraph()">Reset</button>
  <button onclick="network.fit({animation:true})">Fit graph</button>
</div>

<main>
  <div id="network"></div>

  <aside id="details">
    <div class="empty">
      <h3>Unified Graph Explorer</h3>
      Select any node to inspect its attributes and relationships.
      <p>Use the layer filter to explore application and infrastructure separately.</p>
    </div>
  </aside>
</main>

<div class="legend">
  <span><i class="dot" style="background:#2563EB"></i>Application code</span>
  <span><i class="dot" style="background:#F59E0B"></i>Business service</span>
  <span><i class="dot" style="background:#10B981"></i>Database</span>
  <span><i class="dot" style="background:#8B5CF6"></i>Kubernetes cluster</span>
  <span><i class="dot" style="background:#64748B"></i>EC2 server</span>
  <span><i class="dot" style="background:#DC2626"></i>Integration bridge</span>
</div>

<script>
const allNodes = NODE_DATA;
const allEdges = EDGE_DATA;

const nodes = new vis.DataSet(allNodes);
const edges = new vis.DataSet(allEdges);

const network = new vis.Network(
  document.getElementById("network"),
  {nodes, edges},
  {
    physics: {
      enabled: true,
      solver: "forceAtlas2Based",
      forceAtlas2Based: {
        gravitationalConstant: -80,
        centralGravity: 0.012,
        springLength: 140,
        springConstant: 0.05,
        damping: 0.7,
        avoidOverlap: 1
      },
      stabilization: {iterations: 300}
    },
    interaction: {
      hover: true,
      navigationButtons: true,
      keyboard: true
    },
    edges: {
      font: {size: 10, align: "middle"},
      smooth: {enabled: true}
    }
  }
);

network.once("stabilizationIterationsDone", () => {
  network.setOptions({physics: false});
  network.fit({animation: true});
});

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;",
    '"': "&quot;", "'": "&#39;"
  })[c]);
}

function showDetails(id) {
  const node = nodes.get(id);
  if (!node) return;

  const incoming = edges.get({filter: e => e.to === id});
  const outgoing = edges.get({filter: e => e.from === id});

  const attributes = Object.entries(node.attributes || {})
    .filter(([k, v]) => v !== null && v !== "")
    .map(([k, v]) => `
      <div class="attribute">
        <div class="key">${escapeHtml(k)}</div>
        <div class="value">${escapeHtml(
          typeof v === "object" ? JSON.stringify(v) : v
        )}</div>
      </div>
    `).join("");

  function card(e, incomingDirection) {
    const other = nodes.get(incomingDirection ? e.from : e.to);
    if (!other) return "";

    return `<div class="card">
      <b>${escapeHtml(other.label)}</b>
      <div class="muted">${escapeHtml(e.relation)}</div>
    </div>`;
  }

  document.getElementById("details").innerHTML = `
    <div class="panel-title">${escapeHtml(node.label)}</div>
    <div class="muted">${escapeHtml(node.layer)} | ${escapeHtml(node.group)}</div>

    <div class="section-title">Attributes</div>
    ${attributes || '<div class="muted">No additional attributes</div>'}

    <div class="section-title">Incoming (${incoming.length})</div>
    ${incoming.map(e => card(e, true)).join("") || '<div class="muted">None</div>'}

    <div class="section-title">Outgoing (${outgoing.length})</div>
    ${outgoing.map(e => card(e, false)).join("") || '<div class="muted">None</div>'}
  `;

  network.selectNodes([id]);
}

network.on("click", params => {
  if (params.nodes.length) showDetails(params.nodes[0]);
});

function applyFilters() {
  const query = document.getElementById("search").value.toLowerCase().trim();
  const layer = document.getElementById("layer-filter").value;

  const matchingNodes = allNodes.filter(n => {
    const searchText = JSON.stringify([
      n.label, n.group, n.layer, n.attributes
    ]).toLowerCase();

    return (!query || searchText.includes(query)) &&
           (layer === "All" || n.layer === layer);
  });

  const ids = new Set(matchingNodes.map(n => n.id));

  const matchingEdges = allEdges.filter(e =>
    ids.has(e.from) && ids.has(e.to) &&
    (layer === "All" || e.layer === layer ||
     (layer === "Application" && e.layer === "Integration") ||
     (layer === "Infrastructure" && e.layer === "Integration"))
  );

  nodes.clear();
  edges.clear();
  nodes.add(matchingNodes);
  edges.add(matchingEdges);

  document.getElementById("visible-count").textContent =
    matchingNodes.length + " visible nodes";

  network.fit({animation: true});
}

document.getElementById("search").addEventListener("input", applyFilters);
document.getElementById("layer-filter").addEventListener("change", applyFilters);

function resetGraph() {
  document.getElementById("search").value = "";
  document.getElementById("layer-filter").value = "All";

  nodes.clear();
  edges.clear();
  nodes.add(allNodes);
  edges.add(allEdges);

  network.unselectAll();
  network.fit({animation: true});

  document.getElementById("visible-count").textContent =
    allNodes.length + " visible nodes";

  document.getElementById("details").innerHTML =
    '<div class="empty"><h3>Unified Graph Explorer</h3>Select any node to inspect its details.</div>';
}

document.getElementById("visible-count").textContent =
  allNodes.length + " visible nodes";
</script>

</body>
</html>
"""

html = html.replace("NODE_COUNT", str(len(nodes)))
html = html.replace("EDGE_COUNT", str(len(edges)))
html = html.replace("NODE_DATA", json.dumps(nodes))
html = html.replace("EDGE_DATA", json.dumps(edges))

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(html)

print("Unified Graph Explorer generated successfully.")
print("Nodes:", len(nodes))
print("Relationships:", len(edges))
print("Output:", OUTPUT)
