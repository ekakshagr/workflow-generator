import pytest
from schemas import Graph, GraphNode, GraphEdge
from pipeline.presentation.layout import compute_layout, compute_networkx_layout, compute_grid_fallback

# Create a sample 5-node graph
def get_sample_graph():
    return Graph(
        nodes=[
            GraphNode(id="S1", label="Step 1"),
            GraphNode(id="S2", label="Step 2"),
            GraphNode(id="S3", label="Step 3"),
            GraphNode(id="S4", label="Step 4"),
            GraphNode(id="S5", label="Step 5"),
        ],
        edges=[
            GraphEdge(**{"from": "S1", "to": "S2", "label": "Start"}),
            GraphEdge(**{"from": "S2", "to": "S3", "label": "Yes"}),
            GraphEdge(**{"from": "S2", "to": "S4", "label": "No"}),
            GraphEdge(**{"from": "S3", "to": "S5", "label": None}),
            GraphEdge(**{"from": "S4", "to": "S5", "label": None}),
        ]
    )

def test_dagre_layout_positions(mocker):
    # Test that compute_layout returns valid positions (runs Dagre if node is available, or networkx fallback)
    graph = get_sample_graph()
    positions = compute_layout(graph)
    
    assert len(positions) == 5
    for node_id in ["S1", "S2", "S3", "S4", "S5"]:
        assert node_id in positions
        pos = positions[node_id]
        assert pos.id == node_id
        assert isinstance(pos.x, float)
        assert isinstance(pos.y, float)
        assert pos.width == 180.0
        assert pos.height == 80.0

def test_networkx_layout():
    graph = get_sample_graph()
    # Explicitly call networkx layout
    positions = compute_networkx_layout(graph)
    
    assert len(positions) == 5
    for node_id in ["S1", "S2", "S3", "S4", "S5"]:
        assert node_id in positions
        pos = positions[node_id]
        assert pos.id == node_id
        assert pos.width == 180.0
        assert pos.height == 80.0

def test_grid_fallback_layout():
    graph = get_sample_graph()
    # Explicitly call grid fallback
    positions = compute_grid_fallback(graph)
    
    assert len(positions) == 5
    for node_id in ["S1", "S2", "S3", "S4", "S5"]:
        assert node_id in positions
        pos = positions[node_id]
        assert pos.width == 180.0
        assert pos.height == 80.0

def test_no_overlapping_positions():
    # In grid/networkx layout, check that no two nodes share the same exact center coordinate (x, y)
    graph = get_sample_graph()
    positions = compute_networkx_layout(graph)
    
    coord_sets = set()
    for pos in positions.values():
        coord = (pos.x, pos.y)
        assert coord not in coord_sets, f"Nodes overlapping at {coord}"
        coord_sets.add(coord)
