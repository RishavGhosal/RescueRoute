from __future__ import annotations

from typing import Any

import networkx as nx

from .agent_skills import AgentSkillRegistry
from .schemas import RouteResult


class TerrainRouterAgent:
    def __init__(self, skills: dict[str, Any] | None = None) -> None:
        self.skills = skills or AgentSkillRegistry().for_agent("terrain_router")
        self.skill_name = self.skills["skill_name"]

    def run(
        self,
        road_network: dict[str, Any],
        start: str,
        destination: str,
        closures_enabled: bool = True,
        hazards_enabled: bool = True,
    ) -> RouteResult:
        graph = nx.Graph()
        avoided_roads: list[str] = []

        for node in road_network["nodes"]:
            graph.add_node(node)

        for edge in road_network["edges"]:
            status = edge["status"]
            if closures_enabled and status in self.skills["blocked_statuses"]:
                avoided_roads.append(edge["road_id"])
                continue
            graph.add_edge(
                edge["from"],
                edge["to"],
                weight=float(edge["distance"]),
                road_id=edge["road_id"],
                status=status,
                hazard=edge.get("hazard", ""),
            )

        if start not in graph or destination not in graph:
            return RouteResult(
                path=[],
                total_distance=0.0,
                avoided_roads=avoided_roads,
                risk_flags=["UNKNOWN_START_OR_DESTINATION"],
                confidence=0.0,
                explanation="No verified safe route available because the start or destination is not in the road network.",
            )

        try:
            path = nx.shortest_path(graph, start, destination, weight="weight")
        except nx.NetworkXNoPath:
            return RouteResult(
                path=[],
                total_distance=0.0,
                avoided_roads=avoided_roads,
                risk_flags=["NO_VERIFIED_SAFE_ROUTE"],
                confidence=0.0,
                explanation="No verified safe route available.",
            )

        used_roads: list[str] = []
        risk_flags: list[str] = []
        total_distance = 0.0
        contains_impassable = False
        for left, right in zip(path, path[1:]):
            edge = graph[left][right]
            total_distance += float(edge["weight"])
            used_roads.append(edge["road_id"])
            if edge["status"] in self.skills["blocked_statuses"]:
                contains_impassable = True
                risk_flags.append(f"IMPASSABLE_ROAD_USED: {edge['road_id']}")
            if hazards_enabled and edge["status"] in self.skills["review_statuses"]:
                risk_flags.append(f"{edge['status'].upper()}_ROAD: {edge['road_id']}")

        confidence = max(
            float(self.skills["minimum_confidence"]),
            float(self.skills["base_confidence"]) - (float(self.skills["risk_penalty"]) * len(risk_flags)),
        )
        explanation = (
            f"{self.skill_name}: selected the lowest-cost route from {start} to {destination} "
            "while avoiding impassable roads."
        )
        if risk_flags:
            explanation += " The route contains uncertain or hazardous segments and requires human review."

        return RouteResult(
            path=path,
            total_distance=total_distance,
            used_roads=used_roads,
            avoided_roads=avoided_roads,
            risk_flags=risk_flags,
            confidence=confidence,
            explanation=explanation,
            contains_impassable=contains_impassable,
        )
