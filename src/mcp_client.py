from __future__ import annotations

from typing import Any

from . import mcp_server


class MCPClient:
    """Small local client facade for mock MCP-style tool access."""

    def __init__(self) -> None:
        self.tool_call_log: list[str] = []

    def reset_log(self) -> None:
        self.tool_call_log.clear()

    def _record(self, name: str) -> None:
        self.tool_call_log.append(f"[MCP] {name} called")

    def get_scenarios(self) -> list[dict[str, Any]]:
        self._record("get_scenarios")
        return mcp_server.get_scenarios()

    def get_road_closures(self, scenario: str) -> list[dict[str, Any]]:
        self._record("get_road_closures")
        return mcp_server.get_road_closures(scenario)

    def get_hazard_zones(self, scenario: str) -> list[dict[str, Any]]:
        self._record("get_hazard_zones")
        return mcp_server.get_hazard_zones(scenario)

    def get_vehicle_status(self, vehicle_id: str, scenario: str | None = None) -> dict[str, Any]:
        self._record("get_vehicle_status")
        return mcp_server.get_vehicle_status(vehicle_id, scenario)

    def get_shelters(self, scenario: str | None = None) -> list[dict[str, Any]]:
        self._record("get_shelters")
        return mcp_server.get_shelters(scenario)

    def get_shelter(self, shelter_id: str, scenario: str | None = None) -> dict[str, Any]:
        self._record("get_shelter")
        return mcp_server.get_shelter(shelter_id, scenario)

    def get_shelter_needs(self, shelter_id: str, scenario: str | None = None) -> list[dict[str, Any]]:
        self._record("get_shelter_needs")
        return mcp_server.get_shelter_needs(shelter_id, scenario)

    def get_emergency_reports(self, scenario: str) -> list[dict[str, Any]]:
        self._record("get_emergency_reports")
        return mcp_server.get_emergency_reports(scenario)

    def get_road_network(self, scenario: str) -> dict[str, Any]:
        self._record("get_road_network")
        return mcp_server.get_road_network(scenario)

    def get_supplies(self) -> list[dict[str, Any]]:
        self._record("get_supplies")
        return mcp_server.get_supplies()
