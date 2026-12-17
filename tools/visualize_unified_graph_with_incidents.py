
import json
from pathlib import Path

SOURCE = Path("unified-graph/unified-graph-with-incidents.json")
OUTPUT = Path("unified-graph/unified-graph-with-incidents.html")

with SOURCE.open(encoding="utf-8") as f:
    graph = json.load(f)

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

def normalize_value(value):
    """Convert ServiceNow reference objects into readable values."""
    if isinstance(value, dict):
        if "display_value" in value or "value" in value:
            return value.get("display_value") or value.get("value") or ""
        return {
            key: normalize_value(val)
            for key, val in value.items()
        }
    if isinstance(value, list):
        return [normalize_value(item) for item in value]
    return value


nodes = []
edges = []

# Build application and infrastructure nodes
for item in graph["nodes"]:
    domain = item.get("node_domain", "")
    label = item.get("label", item["id"])

    if domain == "infrastructure":
        ci_type = item.get("type", "Infrastructure")
        layer = "Infrastructure"
        color = COLORS.get(ci_type, "#64748B")
        group = ci_type

        attributes = {
            "Layer": layer,
            "CI Name": label,
            "CI Class": ci_type,
            "Source System": item.get("source_system"),
            "Original CI ID": item.get("source_id"),
            **item.get("attributes", {}),
        }

        shape, size = "box", 25

    elif domain == "incident":
        layer = "Incidents"
        color = "#DC2626"
        group = "Incident"

        raw_attributes = normalize_value(item.get("attributes", {}))
        attributes = {
            "Layer": layer,
            "Source System": item.get("source_system"),
            "Incident Number": label,
            **raw_attributes,
        }

        shape, size = "diamond", 24

    else:
        file_type = item.get("file_type", "code")
        layer = "Application"
        color = COLORS.get(file_type, "#2563EB")
        group = file_type.capitalize()

        attributes = {
            "Layer": layer,
            "Source System": item.get("source_system"),
            "Original Graphify ID": item.get("source_id"),
        }

        attributes.update({
            key: value for key, value in item.items()
            if key not in {
                "id", "label", "source_id",
                "source_system", "node_domain"
            }
        })

        shape, size = "dot", 12 if file_type == "code" else 17

    nodes.append({
        "id": item["id"],
        "label": label,
        "title": label,
        "group": group,
        "layer": layer,
        "shape": shape,
        "size": size,
        "color": {
            "background": color,
            "border": color,
            "highlight": {
                "background": color,
                "border": "#0F172A"
            }
        },
        "font": {
            "color": "#1E293B",
            "size": 12,
            "face": "Arial"
        },
        "borderWidth": 2,
        "attributes": normalize_value(attributes),
    })


# Build relationships and identify their layers
for item in graph["links"]:
    relation = item.get("relation", "related_to")

    is_bridge = relation == "IMPLEMENTED_BY"
    is_cmdb = item.get("source_system") == "servicenow_cmdb"

    is_incident_edge = relation == "AFFECTS"

    edge_layer = (
        "Integration" if is_bridge
        else "Incidents" if is_incident_edge
        else "Infrastructure" if is_cmdb
        else "Application"
    )

    edges.append({
        "id": item["id"],
        "from": item["source"],
        "to": item["target"],
        "relation": relation,
        "layer": edge_layer,
        "label": relation if is_bridge else "",
        "title": relation,
        "arrows": {
            "to": {"enabled": True, "scaleFactor": 0.65}
        },
        "color": (
            "#DC2626" if is_bridge or is_incident_edge
            else "#8B5CF6" if is_cmdb
            else "#A8B3C2"
        ),
        "width": 3 if is_bridge or is_incident_edge else (
            1.8 if is_cmdb else 1
        ),
        "dashes": is_bridge,
        "smooth": {
            "enabled": True,
            "type": "continuous"
        },
    })


# Validate graph integrity
node_ids = {node["id"] for node in nodes}

if len(node_ids) != len(nodes):
    raise ValueError("Duplicate node IDs found")

for edge in edges:
    if edge["from"] not in node_ids or edge["to"] not in node_ids:
        raise ValueError(f"Invalid relationship endpoint: {edge}")


# HTML visualizer
html = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">

<title>Unified Application + Infrastructure + Incidents Graph</title>

<script src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>

<style>
* { box-sizing: border-box; }

html, body {
    width: 100%;
    height: 100%;
    margin: 0;
    overflow: hidden;
}

body {
    display: flex;
    flex-direction: column;
    font-family: Arial, sans-serif;
    color: #1e293b;
    background: #f8fafc;
}

header {
    flex: 0 0 auto;
    padding: 13px 20px;
    color: white;
    background: #0f172a;
}

h2 {
    margin: 0 0 4px;
    font-size: 20px;
}

.subtitle {
    color: #cbd5e1;
    font-size: 12px;
}

.stats {
    margin-top: 8px;
    color: #cbd5e1;
    font-size: 12px;
}

.toolbar {
    flex: 0 0 auto;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    padding: 10px 14px;
    background: white;
    border-bottom: 1px solid #e2e8f0;
}

input, select, button {
    padding: 9px 11px;
    border: 1px solid #cbd5e1;
    border-radius: 7px;
    background: white;
    font-size: 13px;
}

input { min-width: 210px; }

button {
    cursor: pointer;
    color: #334155;
}

button:hover { background: #eff6ff; }

button.active {
    color: white;
    background: #1d4ed8;
    border-color: #1d4ed8;
}

main {
    flex: 1 1 auto;
    min-height: 0;
    display: grid;
    grid-template-columns: minmax(0, 1fr) 320px;
    overflow: hidden;
}

#network {
    width: 100%;
    height: 100%;
    min-width: 0;
    min-height: 0;
    overflow: hidden;
    background: #f8fafc;
}

#details {
    min-height: 0;
    overflow-y: auto;
    padding: 18px;
    background: white;
    border-left: 1px solid #e2e8f0;
}

.panel-title {
    font-size: 17px;
    font-weight: bold;
    overflow-wrap: anywhere;
}

.muted {
    color: #64748b;
    font-size: 12px;
    margin-top: 5px;
}

.section-title {
    margin: 20px 0 8px;
    color: #64748b;
    font-size: 11px;
    font-weight: bold;
    text-transform: uppercase;
    letter-spacing: .5px;
}

.attribute {
    padding: 8px 0;
    border-bottom: 1px solid #eef2f7;
    overflow-wrap: anywhere;
}

.key {
    color: #64748b;
    font-size: 11px;
}

.value {
    margin-top: 3px;
    font-size: 12px;
}

.rel {
    margin: 6px 0;
    padding: 9px;
    border: 1px solid #e2e8f0;
    border-radius: 7px;
    font-size: 12px;
    overflow-wrap: anywhere;
}

.legend {
    flex: 0 0 auto;
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    padding: 9px 14px;
    background: white;
    border-top: 1px solid #e2e8f0;
}

.legend span {
    color: #475569;
    font-size: 11px;
}

.dot {
    display: inline-block;
    width: 9px;
    height: 9px;
    margin-right: 5px;
    border-radius: 50%;
}

.empty {
    padding: 30px 8px;
    text-align: center;
    color: #64748b;
    font-size: 13px;
    line-height: 1.6;
}

@media(max-width: 800px) {
    main {
        grid-template-columns: 1fr;
        grid-template-rows: minmax(0, 62fr) minmax(150px, 38fr);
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
    <h2>Unified Application + Infrastructure + Incidents Graph</h2>

    <div class="subtitle">
        Graphify application context integrated with ServiceNow CMDB
    </div>

    <div class="stats">
        <b>NODE_COUNT</b> nodes |
        <b>EDGE_COUNT</b> relationships |
        <span id="visible-count"></span>
    </div>
</header>

<div class="toolbar" role="toolbar" aria-label="Graph views">

    <button class="view-btn active" data-view="All">
        Unified Overview
    </button>

    <button class="view-btn" data-view="Application">
        Application
    </button>

    <button class="view-btn" data-view="Infrastructure">
        Infrastructure
    </button>

    <button class="view-btn" data-view="Integration">
        Integration
    </button>

    <button class="view-btn" data-view="Incidents">
        Incidents
    </button>

    <input
        id="search"
        placeholder="Search visible nodes..."
        aria-label="Search visible nodes"
    >

    <button id="reset">Reset</button>
    <button id="fit">Fit graph</button>

</div>

<main>

    <div id="network"></div>

    <aside id="details">
        <div class="empty">
            <b>Unified Graph Explorer</b>
            <p>Select a node to inspect its attributes and connected relationships.</p>
            <p>Use the view buttons to explore each layer separately.</p>
        </div>
    </aside>

</main>

<div class="legend">
    <span><i class="dot" style="background:#2563EB"></i>Application code</span>
    <span><i class="dot" style="background:#F59E0B"></i>Business service</span>
    <span><i class="dot" style="background:#10B981"></i>Database</span>
    <span><i class="dot" style="background:#8B5CF6"></i>Kubernetes cluster</span>
    <span><i class="dot" style="background:#64748B"></i>EC2 server</span>
    <span><i class="dot" style="background:#DC2626"></i>Incidents / AFFECTS</span>
</div>

<script>

const allNodes = NODE_DATA;
const allEdges = EDGE_DATA;

const nodeById = new Map(allNodes.map(n => [n.id, n]));

const nodes = new vis.DataSet([]);
const edges = new vis.DataSet([]);

let currentView = "All";

const network = new vis.Network(
    document.getElementById("network"),
    {nodes, edges},
    {
        autoResize: true,

        nodes: {
            shadow: {
                enabled: true,
                color: "rgba(15,23,42,.16)",
                size: 8,
                x: 2,
                y: 3
            },
            borderWidth: 2
        },

        edges: {
            font: {
                size: 9,
                align: "middle",
                background: "rgba(248,250,252,.8)"
            },
            smooth: {
                enabled: true,
                type: "continuous"
            }
        },

        physics: {
            enabled: true,
            solver: "forceAtlas2Based",

            forceAtlas2Based: {
                gravitationalConstant: -100,
                centralGravity: 0.012,
                springLength: 145,
                springConstant: 0.04,
                damping: 0.75,
                avoidOverlap: 1
            },

            stabilization: {
                enabled: true,
                iterations: 250
            }
        },

        interaction: {
            hover: true,
            tooltipDelay: 120,
            navigationButtons: true,
            keyboard: true,
            hideEdgesOnDrag: true
        }
    }
);


network.once("stabilizationIterationsDone", () => {
    network.setOptions({
        physics: {enabled: false}
    });

    network.fit({
        animation: {
            duration: 500,
            easingFunction: "easeInOutQuad"
        }
    });
});


function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, c => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[c]);
}


function getVisibleData() {

    const query = document
        .getElementById("search")
        .value.toLowerCase().trim();

    let visible;

    if (currentView === "All") {
        visible = allNodes;

    } else if (currentView === "Integration") {

        const bridgeEdges = allEdges.filter(
            e => e.layer === "Integration"
        );

        const ids = new Set(
            bridgeEdges.flatMap(e => [e.from, e.to])
        );

        visible = allNodes.filter(n => ids.has(n.id));

    } else if (currentView === "Incidents") {

        const incidentEdges = allEdges.filter(
            e => e.relation === "AFFECTS"
        );

        const ids = new Set(
            incidentEdges.flatMap(e => [e.from, e.to])
        );

        visible = allNodes.filter(n => ids.has(n.id));

    } else {

        visible = allNodes.filter(
            n => n.layer === currentView
        );

    }

    if (query) {
        visible = visible.filter(n =>
            JSON.stringify([
                n.label,
                n.group,
                n.attributes
            ]).toLowerCase().includes(query)
        );
    }

    const ids = new Set(visible.map(n => n.id));

    const visibleEdges = allEdges.filter(e =>
        ids.has(e.from) &&
        ids.has(e.to) &&
        (
            currentView === "All" ||
            (
                currentView === "Integration"
                ? e.layer === "Integration"
                : currentView === "Incidents"
                    ? e.relation === "AFFECTS"
                    : e.layer === currentView
            )
        )
    );

    return {visible, visibleEdges};
}


function renderView() {

    const {visible, visibleEdges} = getVisibleData();

    nodes.clear();
    edges.clear();

    nodes.add(visible);
    edges.add(visibleEdges);

    document.getElementById("visible-count").textContent =
        `${visible.length} visible nodes, ${visibleEdges.length} visible relationships`;

    network.unselectAll();

    document.getElementById("details").innerHTML = `
        <div class="empty">
            <b>${escapeHtml(
                currentView === "All"
                    ? "Unified Overview"
                    : currentView + " View"
            )}</b>
            <p>Select a node to inspect its attributes and relationships.</p>
        </div>
    `;

    network.fit({
        animation: {
            duration: 450,
            easingFunction: "easeInOutQuad"
        }
    });
}


function showDetails(id) {

    const node = nodeById.get(id);

    if (!node) return;

    const incoming = allEdges.filter(e => e.to === id);
    const outgoing = allEdges.filter(e => e.from === id);

    const attributes = Object.entries(node.attributes || {})
        .filter(([, value]) => value !== null && value !== "")
        .map(([key, value]) => `
            <div class="attribute">
                <div class="key">${escapeHtml(key)}</div>
                <div class="value">${escapeHtml(
                    typeof value === "object"
                        ? JSON.stringify(value)
                        : value
                )}</div>
            </div>
        `).join("");


    function relationshipCard(edge, incomingDirection) {

        const other = nodeById.get(
            incomingDirection ? edge.from : edge.to
        );

        if (!other) return "";

        return `
            <div class="rel">
                <b>${escapeHtml(other.label)}</b>
                <div class="muted">
                    ${escapeHtml(edge.relation)}
                </div>
            </div>
        `;
    }


    document.getElementById("details").innerHTML = `

        <div class="panel-title">
            ${escapeHtml(node.label)}
        </div>

        <div class="muted">
            ${escapeHtml(node.layer)} · ${escapeHtml(node.group)}
        </div>

        <div class="section-title">Attributes</div>

        ${attributes || '<div class="muted">No additional attributes</div>'}

        <div class="section-title">
            Incoming relationships (${incoming.length})
        </div>

        ${incoming.map(e => relationshipCard(e, true)).join("")
            || '<div class="muted">None</div>'}

        <div class="section-title">
            Outgoing relationships (${outgoing.length})
        </div>

        ${outgoing.map(e => relationshipCard(e, false)).join("")
            || '<div class="muted">None</div>'}

    `;

    network.selectNodes([id]);
}


network.on("click", params => {
    if (params.nodes.length) {
        showDetails(params.nodes[0]);
    }
});


document.querySelectorAll(".view-btn").forEach(button => {

    button.addEventListener("click", () => {

        currentView = button.dataset.view;

        document.querySelectorAll(".view-btn").forEach(item => {
            item.classList.toggle("active", item === button);
        });

        document.getElementById("search").value = "";

        renderView();

    });

});


document.getElementById("search").addEventListener(
    "input",
    renderView
);


document.getElementById("reset").addEventListener("click", () => {

    currentView = "All";

    document.getElementById("search").value = "";

    document.querySelectorAll(".view-btn").forEach(item => {
        item.classList.toggle("active", item.dataset.view === "All");
    });

    renderView();

});


document.getElementById("fit").addEventListener("click", () => {
    network.fit({animation: true});
});


renderView();


/* Resize graph when browser layout changes */
if (window.ResizeObserver) {

    const observer = new ResizeObserver(() => {
        network.redraw();
    });

    observer.observe(document.getElementById("network"));

}

window.addEventListener("resize", () => {
    network.redraw();
});

</script>

</body>
</html>
"""

html = (
    html.replace("NODE_COUNT", str(len(nodes)))
        .replace("EDGE_COUNT", str(len(edges)))
        .replace("NODE_DATA", json.dumps(nodes))
        .replace("EDGE_DATA", json.dumps(edges))
)

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(html, encoding="utf-8")

print("Unified Graph Explorer generated successfully.")
print("Nodes:", len(nodes))
print("Relationships:", len(edges))
print(
    "Integration bridges:",
    sum(1 for e in edges if e["layer"] == "Integration")
)
print("Output:", OUTPUT)
