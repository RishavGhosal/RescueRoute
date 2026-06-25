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
    assert len(route.alternate_routes) >= 3
    assert route.score > 0
    assert route.alternate_routes[0].score >= route.alternate_routes[1].score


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


def test_route_ranking_uses_shelter_metadata():
    network = {
        "nodes": ["Supply Hub", "Short Risky", "Long Safe", "Shelter"],
        "edges": [
            {"from": "Supply Hub", "to": "Short Risky", "road_id": "Short Risky A", "distance": 1, "travel_time_min": 3, "status": "hazardous", "hazard": "smoke", "risk_score": 0.9},
            {"from": "Short Risky", "to": "Shelter", "road_id": "Short Risky B", "distance": 1, "travel_time_min": 3, "status": "hazardous", "hazard": "smoke", "risk_score": 0.9},
            {"from": "Supply Hub", "to": "Long Safe", "road_id": "Long Safe A", "distance": 3, "travel_time_min": 7, "status": "open", "hazard": "", "risk_score": 0.02},
            {"from": "Long Safe", "to": "Shelter", "road_id": "Long Safe B", "distance": 3, "travel_time_min": 7, "status": "open", "hazard": "", "risk_score": 0.02},
        ],
    }
    route = TerrainRouterAgent().run(
        network,
        "Supply Hub",
        "Shelter",
        destination_metadata={"available_capacity": 180, "safety_score": 0.95},
    )

    assert route.path == ["Supply Hub", "Long Safe", "Shelter"]
    assert route.destination_metadata["available_capacity"] == 180
    assert route.score_breakdown["capacity_bonus"] > 0
