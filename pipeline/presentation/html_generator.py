import json
import logging
import subprocess
import time
from pathlib import Path
import config
from schemas import Graph, WorkflowKnowledge

logger = logging.getLogger("pipeline.presentation.html_generator")

def generate_html(graph: Graph, knowledge: WorkflowKnowledge, positions: dict, output_path: Path) -> Path:
    """
    Generates the self-contained workflow.html file.
    Runs npm run build in the frontend/ directory, injects the graph and knowledge data,
    and saves the output. Fallback is applied if build fails.
    """
    start_time = time.time()
    logger.info("Starting HTML generation...")

    project_root = Path(__file__).resolve().parent.parent.parent
    frontend_dir = project_root / "frontend"
    dist_html_path = frontend_dir / "dist" / "index.html"

    # Try building the frontend
    build_success = False
    try:
        logger.info(f"Running npm run build in {frontend_dir}...")
        proc = subprocess.run(
            ["npm", "run", "build"],
            cwd=str(frontend_dir),
            capture_output=True,
            text=True,
            check=True,
            shell=True  # Important on Windows for resolving npm
        )
        logger.info("Frontend build succeeded.")
        build_success = True
    except Exception as e:
        logger.warning(f"Frontend build failed: {e}. Attempting to use existing build or fallback.")

    # Read the bundled HTML file
    html_content = ""
    if dist_html_path.exists():
        try:
            with open(dist_html_path, "r", encoding="utf-8") as f:
                html_content = f.read()
            logger.info("Loaded pre-built HTML from frontend/dist/index.html.")
        except Exception as e:
            logger.error(f"Failed to read existing build file: {e}")

    # CDN/Vanilla JS HTML Fallback (Option B) if no build exists
    if not html_content:
        logger.warning("No React Flow build found. Falling back to CDN layout template (Option B).")
        html_content = get_cdn_fallback_template()

    # Formulate the payload for injection
    nodes_list = []
    for node in graph.nodes:
        pos = positions.get(node.id)
        nodes_list.append({
            "id": node.id,
            "label": node.label,
            "position": {
                "x": pos.x if pos else 0.0,
                "y": pos.y if pos else 0.0
            }
        })

    edges_list = []
    for edge in graph.edges:
        edges_list.append({
            "from": edge.from_node,
            "to": edge.to,
            "label": edge.label
        })

    payload = {
        "graph": {
            "nodes": nodes_list,
            "edges": edges_list
        },
        "knowledge": json.loads(knowledge.model_dump_json())
    }

    # Inject payload into the HTML <script id="workflow-data"> block
    injected_marker = '<script id="workflow-data" type="application/json">'
    if injected_marker in html_content:
        try:
            # We locate the marker and replace the content inside the script block
            parts = html_content.split(injected_marker)
            # Find the closing script tag of the workflow-data block
            closing_script_marker = '</script>'
            after_marker = parts[1].split(closing_script_marker, 1)
            
            # Reconstruct the HTML with the real data
            serialized_payload = json.dumps(payload, indent=2)
            html_content = parts[0] + injected_marker + "\n" + serialized_payload + "\n" + closing_script_marker + after_marker[1]
            logger.info("Successfully injected workflow data JSON into HTML script tag.")
        except Exception as e:
            logger.error(f"Data injection failed: {e}")
            raise RuntimeError(f"Failed to inject data into HTML template: {e}")
    else:
        logger.error("Could not find <script id=\"workflow-data\"> tag in build HTML template.")
        # Fallback - just append script tag before body close
        serialized_payload = json.dumps(payload, indent=2)
        script_tag = f'\n<script id="workflow-data" type="application/json">\n{serialized_payload}\n</script>\n'
        if "</body>" in html_content:
            html_content = html_content.replace("</body>", f"{script_tag}</body>")
        else:
            html_content += script_tag

    # Write output to file
    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html_content)
    except Exception as e:
        logger.error(f"Failed to write output HTML to {output_path}: {e}")
        raise

    file_size = output_path.stat().st_size
    duration = time.time() - start_time
    logger.info(f"HTML generation completed in {duration:.4f}s. Output file: {output_path} ({file_size} bytes).")

    return output_path

def get_cdn_fallback_template() -> str:
    """
    Returns a simple, standalone interactive HTML page powered by Cytoscape.js and pure CSS.
    Requires no build steps and falls back gracefully when React Flow building fails.
    """
    return """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Workflow View (Fallback Mode)</title>
    <!-- Use Cytoscape for layout rendering -->
    <script src="https://cdnjs.cloudflare.com/ajax/libs/cytoscape/3.28.1/cytoscape.min.js"></script>
    <style>
        body {
            margin: 0; padding: 0;
            font-family: 'Inter', system-ui, -apple-system, sans-serif;
            background-color: #0f172a; color: #f1f5f9;
            display: flex; height: 100vh; overflow: hidden;
        }
        #cy { flex: 1; height: 100%; }
        #panel {
            width: 380px; background-color: #1e293b;
            border-left: 1px solid #334155; display: flex;
            flex-direction: column; padding: 20px; overflow-y: auto;
            box-shadow: -4px 0 20px rgba(0, 0, 0, 0.4);
        }
        h2, h3, h4 { margin-top: 0; color: #f8fafc; }
        .badge {
            background-color: #3b82f6; color: white;
            padding: 2px 8px; border-radius: 4px;
            font-size: 12px; font-weight: bold; margin-right: 8px;
        }
        .section-title {
            font-size: 11px; text-transform: uppercase;
            letter-spacing: 0.05em; color: #94a3b8; margin: 15px 0 5px 0;
        }
        p, li { font-size: 13.5px; color: #cbd5e1; line-height: 1.6; }
        ul { padding-left: 20px; margin: 0; }
        #search-container {
            position: absolute; top: 20px; left: 50%;
            transform: translateX(-50%); z-index: 100;
        }
        #search {
            width: 300px; padding: 10px 18px; border-radius: 20px;
            border: 1px solid #334155; background-color: #1e293b;
            color: #f8fafc; outline: none;
        }
    </style>
</head>
<body>
    <div id="search-container">
        <input type="text" id="search" placeholder="Search workflow steps...">
    </div>
    <div id="cy"></div>
    <div id="panel">
        <div id="panel-content">
            <p style="text-align: center; color: #64748b; margin-top: 50px;">
                Select a step node in the graph to view full details.
            </p>
        </div>
    </div>

    <script id="workflow-data" type="application/json">
    {}
    </script>

    <script>
        document.addEventListener('DOMContentLoaded', function() {
            const dataTag = document.getElementById('workflow-data');
            const data = JSON.parse(dataTag.textContent || '{}');
            const graph = data.graph || { nodes: [], edges: [] };
            const knowledge = data.knowledge || { steps: [] };

            const cyNodes = graph.nodes.map(n => ({
                data: {
                    id: n.id,
                    label: n.label,
                    actor: (knowledge.steps.find(s => s.step_id === n.id) || {}).actor || ''
                },
                position: n.position || { x: 100, y: 100 }
            }));

            const cyEdges = graph.edges.map((e, idx) => ({
                data: {
                    id: 'e' + idx,
                    source: e.from,
                    target: e.to,
                    label: e.label || ''
                }
            }));

            const cy = cytoscape({
                container: document.getElementById('cy'),
                elements: [...cyNodes, ...cyEdges],
                style: [
                    {
                        selector: 'node',
                        style: {
                            'background-color': '#1e293b',
                            'border-width': 2,
                            'border-color': '#475569',
                            'label': 'data(label)',
                            'color': '#f8fafc',
                            'text-valign': 'center',
                            'text-halign': 'center',
                            'width': 180,
                            'height': 80,
                            'shape': 'round-rectangle',
                            'font-size': '12px',
                            'font-weight': 'bold',
                            'text-wrap': 'wrap',
                            'text-max-width': 160
                        }
                    },
                    {
                        selector: 'edge',
                        style: {
                            'width': 2,
                            'line-color': '#64748b',
                            'target-arrow-color': '#64748b',
                            'target-arrow-shape': 'triangle',
                            'curve-style': 'bezier',
                            'label': 'data(label)',
                            'color': '#cbd5e1',
                            'font-size': '10px',
                            'text-background-color': '#0f172a',
                            'text-background-opacity': 0.8,
                            'text-background-padding': 3
                        }
                    },
                    {
                        selector: 'node:selected',
                        style: {
                            'border-color': '#3b82f6',
                            'border-width': 4
                        }
                    }
                ],
                layout: {
                    name: 'preset' // use precalculated layout coords from Python
                }
            });

            // Populate side panel on click
            cy.on('tap', 'node', function(evt) {
                const node = evt.target;
                const stepId = node.id();
                const stepK = knowledge.steps.find(s => s.step_id === stepId);
                
                if (stepK) {
                    let html = `
                        <div style="display:flex; align-items:center; margin-bottom:15px;">
                            <span class="badge">${stepId}</span>
                            <h3 style="margin:0;">${stepK.title}</h3>
                        </div>
                        <div class="section-title">Summary</div>
                        <p>${stepK.summary}</p>
                        <div class="section-title">Description</div>
                        <p>${stepK.description}</p>
                        <div class="section-title">Purpose</div>
                        <p>${stepK.purpose || 'N/A'}</p>
                    `;
                    
                    const addList = (title, items) => {
                        if (items && items.length > 0) {
                            html += `<div class="section-title">${title}</div><ul>`;
                            items.forEach(item => {
                                html += `<li>${item}</li>`;
                            });
                            html += `</ul>`;
                        }
                    };

                    addList("Activities", stepK.activities);
                    addList("Possible Outcomes", stepK.possible_outcomes);
                    addList("Important Notes", stepK.important_notes);
                    addList("Related Documents", stepK.related_documents);

                    document.getElementById('panel-content').innerHTML = html;
                }
            });

            // Implement simple search
            const searchInput = document.getElementById('search');
            searchInput.addEventListener('input', function(e) {
                const query = e.target.value.toLowerCase().trim();
                if (!query) {
                    cy.elements().style('opacity', 1);
                    return;
                }

                cy.elements().forEach(ele => {
                    if (ele.isNode()) {
                        const stepK = knowledge.steps.find(s => s.step_id === ele.id());
                        if (stepK) {
                            const match = stepK.title.toLowerCase().includes(query) ||
                                          stepK.summary.toLowerCase().includes(query) ||
                                          stepK.description.toLowerCase().includes(query) ||
                                          (stepK.activities && stepK.activities.some(a => a.toLowerCase().includes(query)));
                            ele.style('opacity', match ? 1 : 0.2);
                        } else {
                            ele.style('opacity', 0.2);
                        }
                    } else {
                        // Dim edges
                        ele.style('opacity', 0.2);
                    }
                });
            });
        });
    </script>
</body>
</html>
"""
