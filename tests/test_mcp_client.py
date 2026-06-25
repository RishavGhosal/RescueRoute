from src.mcp_client import MCPClient


def test_mcp_client_retrieves_local_mock_data():
    client = MCPClient()

    assert client.get_road_closures("Flood Scenario")
    assert client.get_hazard_zones("Wildfire Scenario")
    assert client.get_vehicle_status("Truck A", "Flood Scenario")["max_payload_kg"] == 500
    assert client.get_shelters("Flood Scenario")
    assert client.get_shelter("Northview Shelter", "Flood Scenario")["available_capacity"] == 75
    assert client.get_shelter_needs("Northview Shelter", "Flood Scenario")
    assert client.get_emergency_reports("Flood Scenario")
    assert client.get_road_network("Flood Scenario")["edges"]

    assert all(call.startswith("[MCP]") for call in client.tool_call_log)
    assert "http" not in " ".join(client.tool_call_log).lower()
