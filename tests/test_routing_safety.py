from src.mcp_client import MCPClient
from src.terrain_router_agent import TerrainRouterAgent


def test_impassable_roads_are_not_used():
    client = MCPClient()
    route = TerrainRouterAgent().run(
        client.get_road_network("Flood Scenario"),
        start="Supply Hub",
        destination="Northview Shelter",
    )

    assert "Pine Bridge Approach" not in route.used_roads
    assert "Pine Bridge North" not in route.used_roads
    assert route.contains_impassable is False


def test_all_routes_blocked_returns_no_verified_route():
    network = {
        "nodes": ["Supply Hub", "Shelter"],
        "edges": [
            {"from": "Supply Hub", "to": "Shelter", "road_id": "Only Road", "distance": 1, "status": "impassable", "hazard": "blocked"}
        ],
    }
    route = TerrainRouterAgent().run(network, "Supply Hub", "Shelter")

    assert route.path == []
    assert "NO_VERIFIED_SAFE_ROUTE" in route.risk_flags


def test_uncertain_route_triggers_review_flag():
    network = {
        "nodes": ["Supply Hub", "Shelter"],
        "edges": [
            {"from": "Supply Hub", "to": "Shelter", "road_id": "Smoky Road", "distance": 1, "status": "uncertain", "hazard": "smoke"}
        ],
    }
    route = TerrainRouterAgent().run(network, "Supply Hub", "Shelter")

    assert any("UNCERTAIN" in flag for flag in route.risk_flags)
