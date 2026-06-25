from src.graph_visualization import build_route_network_dot
from src.mcp_client import MCPClient


def test_route_network_dot_marks_selected_route_and_hazards():
    network = MCPClient().get_road_network("Flood Scenario")

    dot = build_route_network_dot(
        network,
        selected_route=["Supply Hub", "Hill Junction", "Northview Shelter"],
        ranked_routes=[{"path": ["Supply Hub", "River Road", "Northview Shelter"]}],
    )

    assert "graph RescueRoute" in dot
    assert "Northview Shelter" in dot
    assert "Pine Bridge Approach" in dot
    assert "impassable" in dot
    assert "penwidth=3.0" in dot
