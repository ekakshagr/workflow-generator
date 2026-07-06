import os
import sys
import json
import logging
import subprocess
from pathlib import Path
from typing import Dict

from schemas import Graph, NodePosition

logger = logging.getLogger("pipeline.presentation.layout")

def compute_grid_fallback(graph: Graph) -> Dict[str, NodePosition]:
    """Arranges nodes in a simple left-to-right grid layout."""
    logger.info("Using Grid layout fallback...")
    positions = {}
    node_width = 180.0
    node_height = 80.0
    cols = 3
    x_spacing = 250.0
    y_spacing = 150.0
    
    for idx, node in enumerate(graph.nodes):
        col = idx % cols
        row = idx // cols
        positions[node.id] = NodePosition(
            id=node.id,
            x=float(col * x_spacing + 100.0),
            y=float(row * y_spacing + 100.0),
            width=node_width,
            height=node_height
        )
    return positions

def compute_networkx_layout(graph: Graph) -> Dict[str, NodePosition]:
    """Arranges nodes in a layered hierarchical layout using NetworkX."""
    import networkx as nx
    logger.info("Running NetworkX hierarchical layered layout...")

    G = nx.DiGraph()
    for node in graph.nodes:
        G.add_node(node.id)
    for edge in graph.edges:
        G.add_edge(edge.from_node, edge.to)

    # Build layers using topological generations (or BFS if cycles exist)
    try:
        generations = list(nx.topological_generations(G))
    except nx.NetworkXUnfeasible:
        # Graph has cycles, fallback to BFS from source nodes
        generations = []
        visited = set()
        sources = [n for n, d in G.in_degree() if d == 0]
        if not sources:
            sources = list(G.nodes())[:1]
        
        current_layer = list(sources)
        while current_layer:
            generations.append(current_layer)
            visited.update(current_layer)
            next_layer = []
            for u in current_layer:
                for v in G.neighbors(u):
                    if v not in visited and v not in next_layer:
                        next_layer.append(v)
            current_layer = next_layer
            
            remaining = [n for n in G.nodes() if n not in visited]
            if remaining:
                generations.append(remaining)

    positions = {}
    node_width = 180.0
    node_height = 80.0
    x_spacing = 250.0
    y_spacing = 150.0

    # Center and assign coordinates
    for layer_idx, layer in enumerate(generations):
        layer_width = (len(layer) - 1) * x_spacing
        for node_idx, node_id in enumerate(layer):
            x = (node_idx * x_spacing) - (layer_width / 2.0)
            y = layer_idx * y_spacing
            positions[node_id] = NodePosition(
                id=node_id,
                x=float(x) + 400.0,  # Offset to ensure positive coordinates
                y=float(y) + 100.0,
                width=node_width,
                height=node_height
            )

    # Fill in any orphaned nodes
    for node in graph.nodes:
        if node.id not in positions:
            positions[node.id] = NodePosition(
                id=node.id,
                x=400.0,
                y=100.0,
                width=node_width,
                height=node_height
            )
    return positions

def compute_layout(graph: Graph) -> Dict[str, NodePosition]:
    """
    Accepts graph.json nodes and edges.
    Returns a dict mapping node ID -> NodePosition.
    Uses a Node.js subprocess with Dagre, or falls back to NetworkX layout,
    or falls back to a grid layout.
    """
    logger.info("Computing layout coordinates for graph...")

    # 1. Try Dagre via subprocess
    worker_path = Path(__file__).resolve().parent / "layout_worker.js"
    project_root = Path(__file__).resolve().parent.parent.parent
    frontend_node_modules = project_root / "frontend" / "node_modules"

    if worker_path.exists():
        try:
            env = os.environ.copy()
            env["NODE_PATH"] = str(frontend_node_modules) + os.pathsep + env.get("NODE_PATH", "")
            
            graph_json_str = graph.model_dump_json(by_alias=True)

            logger.info("Attempting Dagre layout via Node.js subprocess...")
            proc = subprocess.run(
                ["node", str(worker_path)],
                input=graph_json_str,
                text=True,
                capture_output=True,
                env=env,
                check=True
            )
            positions_raw = json.loads(proc.stdout)
            
            positions = {}
            for node_id, pos_data in positions_raw.items():
                positions[node_id] = NodePosition.model_validate(pos_data)

            logger.info("Dagre layout computed successfully.")
            return positions

        except (subprocess.SubprocessError, FileNotFoundError, json.JSONDecodeError, Exception) as e:
            logger.warning(f"Dagre subprocess layout failed/unavailable: {e}. Falling back to NetworkX.")
    else:
        logger.warning("layout_worker.js not found. Falling back to NetworkX.")

    # 2. Try NetworkX layout
    try:
        return compute_networkx_layout(graph)
    except Exception as e:
        logger.warning(f"NetworkX layout failed: {e}. Falling back to simple Grid layout.")

    # 3. Simple Grid fallback
    return compute_grid_fallback(graph)
