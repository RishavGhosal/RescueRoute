from __future__ import annotations

from typing import Any

from .agent_skills import AgentSkillRegistry
from .manifest_agent import ManifestAgent
from .mcp_client import MCPClient
from .safety_review_agent import SafetyReviewAgent
from .schemas import Recommendation, SafetyReviewResult
from .signal_ingest_agent import SignalIngestAgent
from .terrain_router_agent import TerrainRouterAgent


class RescueRouteOrchestrator:
    def __init__(
        self,
        mcp_client: MCPClient | None = None,
        signal_agent: SignalIngestAgent | None = None,
        router_agent: TerrainRouterAgent | None = None,
        manifest_agent: ManifestAgent | None = None,
        safety_agent: SafetyReviewAgent | None = None,
        skill_registry: AgentSkillRegistry | None = None,
    ) -> None:
        self.skill_registry = skill_registry or AgentSkillRegistry()
        self.mcp_client = mcp_client or MCPClient()
        self.signal_agent = signal_agent or SignalIngestAgent(self.skill_registry.for_agent("signal_ingest"))
        self.router_agent = router_agent or TerrainRouterAgent(self.skill_registry.for_agent("terrain_router"))
        self.manifest_agent = manifest_agent or ManifestAgent(self.skill_registry.for_agent("manifest"))
        self.safety_agent = safety_agent or SafetyReviewAgent(self.skill_registry.for_agent("safety_review"))

    @property
    def mcp_tool_calls(self) -> list[str]:
        return list(getattr(self.mcp_client, "tool_call_log", []))

    def get_scenarios(self) -> list[dict[str, Any]]:
        return self.mcp_client.get_scenarios()

    def get_shelters(self, scenario: str | None = None) -> list[dict[str, Any]]:
        return self.mcp_client.get_shelters(scenario)

    def get_agent_skill_summary(self) -> list[dict[str, Any]]:
        return self.skill_registry.summary()

    def run_signal_ingest(self, scenario: str):
        reports = self.mcp_client.get_emergency_reports(scenario)
        return self.signal_agent.run(reports)

    def run_route_planning(
        self,
        scenario: str,
        destination_shelter: str,
        vehicle_id: str,
        closures_enabled: bool = True,
        hazards_enabled: bool = True,
    ):
        road_network = self.mcp_client.get_road_network(scenario)
        vehicle = self.mcp_client.get_vehicle_status(vehicle_id, scenario)
        shelter = self.mcp_client.get_shelter(destination_shelter, scenario)
        return self.router_agent.run(
            road_network=road_network,
            start=vehicle["start_location"],
            destination=destination_shelter,
            destination_metadata=shelter,
            closures_enabled=closures_enabled,
            hazards_enabled=hazards_enabled,
        )

    def run_manifest(self, scenario: str, destination_shelter: str, vehicle_id: str):
        shelter_needs = self.mcp_client.get_shelter_needs(destination_shelter, scenario)
        vehicle = self.mcp_client.get_vehicle_status(vehicle_id, scenario)
        supplies = self.mcp_client.get_supplies()
        return self.manifest_agent.run(shelter_needs, supplies, vehicle["max_payload_kg"])

    def run_safety_review(
        self,
        route,
        manifest,
        reports,
        vehicle_capacity_kg: float,
        confidence_threshold: float,
    ) -> SafetyReviewResult:
        return self.safety_agent.run(route, manifest, reports, vehicle_capacity_kg, confidence_threshold)

    def run_full_workflow(
        self,
        scenario: str,
        destination_shelter: str,
        vehicle_id: str,
        confidence_threshold: float = 0.7,
        closures_enabled: bool = True,
        hazards_enabled: bool = True,
    ) -> Recommendation:
        if hasattr(self.mcp_client, "reset_log"):
            self.mcp_client.reset_log()

        emergency_reports = self.mcp_client.get_emergency_reports(scenario)
        road_network = self.mcp_client.get_road_network(scenario)
        self.mcp_client.get_road_closures(scenario)
        self.mcp_client.get_hazard_zones(scenario)
        vehicle = self.mcp_client.get_vehicle_status(vehicle_id, scenario)
        shelter = self.mcp_client.get_shelter(destination_shelter, scenario)
        shelter_needs = self.mcp_client.get_shelter_needs(destination_shelter, scenario)
        supplies = self.mcp_client.get_supplies()

        extracted_reports = self.signal_agent.run(emergency_reports)
        route = self.router_agent.run(
            road_network=road_network,
            start=vehicle["start_location"],
            destination=destination_shelter,
            destination_metadata=shelter,
            closures_enabled=closures_enabled,
            hazards_enabled=hazards_enabled,
        )
        manifest = self.manifest_agent.run(shelter_needs, supplies, vehicle["max_payload_kg"])
        safety_review = self.safety_agent.run(
            route=route,
            manifest=manifest,
            reports=extracted_reports,
            vehicle_capacity_kg=vehicle["max_payload_kg"],
            confidence_threshold=confidence_threshold,
        )

        warnings = list(safety_review.warnings)
        if safety_review.safety_status == "FAIL":
            warnings.append("Recommendation failed safety review and should not be approved in the simulation.")

        return Recommendation(
            scenario=scenario,
            destination_shelter=destination_shelter,
            vehicle_id=vehicle_id,
            extracted_reports=extracted_reports,
            route=route,
            manifest=manifest,
            safety_review=safety_review,
            warnings=warnings,
            confidence_scores={
                "route": route.confidence,
                "lowest_report": min((report.confidence for report in extracted_reports), default=0.0),
            },
            human_review_required=True,
            approval_status="PENDING_HUMAN_REVIEW",
            simulated_decision=None,
            mcp_tool_calls=self.mcp_tool_calls,
            agent_skill_summary=self.get_agent_skill_summary(),
        )
