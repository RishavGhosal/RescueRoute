from __future__ import annotations

from itertools import islice
from typing import Any

import networkx as nx

from .agent_skills import AgentSkillRegistry
from .schemas import RouteAlternative, RouteResult


class TerrainRouterAgent:
    def __init__(self, skills: dict[str, Any] | None = None) -> None:
        self.skills = skills or AgentSkillRegistry().for_agent("terrain_router")
        self.skill_name = self.skills["skill_name"]

    def run(
        self,
        road_network: dict[str, Any],
        start: str,
        destination: str,
        destination_metadata: dict[str, Any] | None = None,
        closures_enabled: bool = True,
        hazards_enabled: bool = True,
    ) -> RouteResult:
        graph = nx.Graph()
        avoided_roads: list[str] = []
        shelter_metadata = destination_metadata or {}

        for node in road_network["nodes"]:
            graph.add_node(node, **road_network.get("locations", {}).get(node, {}))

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
                hazard_type=edge.get("hazard_type", ""),
                risk_score=float(edge.get("risk_score", 0.0)),
                travel_time_min=float(edge.get("travel_time_min", edge["distance"])),
            )

        if start not in graph or destination not in graph:
            return RouteResult(
                path=[],
                total_distance=0.0,
                avoided_roads=avoided_roads,
                risk_flags=["UNKNOWN_START_OR_DESTINATION"],
                confidence=0.0,
                explanation="No verified safe route available because the start or destination is not in the road network.",
                destination_metadata=shelter_metadata,
            )

        try:
            candidate_paths = list(islice(nx.shortest_simple_paths(graph, start, destination, weight="weight"), 8))
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return RouteResult(
                path=[],
                total_distance=0.0,
                avoided_roads=avoided_roads,
                risk_flags=["NO_VERIFIED_SAFE_ROUTE"],
                confidence=0.0,
                explanation="No verified safe route available.",
                destination_metadata=shelter_metadata,
            )

        ranked_routes = sorted(
            (
                self._score_path(graph, path, shelter_metadata, hazards_enabled)
                for path in candidate_paths
            ),
            key=lambda route: route.score,
            reverse=True,
        )
        ranked_routes = [route.model_copy(update={"rank": index + 1}) for index, route in enumerate(ranked_routes)]

        if not ranked_routes:
            return RouteResult(
                path=[],
                total_distance=0.0,
                avoided_roads=avoided_roads,
                risk_flags=["NO_VERIFIED_SAFE_ROUTE"],
                confidence=0.0,
                explanation="No verified safe route available.",
                destination_metadata=shelter_metadata,
            )

        selected = ranked_routes[0]
        confidence = max(
            float(self.skills["minimum_confidence"]),
            float(self.skills["base_confidence"]) - (float(self.skills["risk_penalty"]) * len(selected.risk_flags)),
        )
        explanation = (
            f"{self.skill_name}: ranked {len(ranked_routes)} candidate route(s) from {start} to {destination} "
            "using distance, travel time, road risk, hazard exposure, shelter capacity, and shelter safety metadata."
        )
        if selected.risk_flags:
            explanation += " The top route contains uncertain or hazardous segments and requires human review."

        return RouteResult(
            path=selected.path,
            total_distance=selected.total_distance,
            total_time_min=selected.total_time_min,
            used_roads=selected.used_roads,
            avoided_roads=avoided_roads,
            risk_flags=selected.risk_flags,
            confidence=confidence,
            explanation=explanation,
            contains_impassable=selected.contains_impassable,
            score=selected.score,
            score_breakdown=selected.score_breakdown,
            alternate_routes=ranked_routes,
            destination_metadata=shelter_metadata,
        )

    def _score_path(
        self,
        graph: nx.Graph,
        path: list[str],
        shelter_metadata: dict[str, Any],
        hazards_enabled: bool,
    ) -> RouteAlternative:
        used_roads: list[str] = []
        risk_flags: list[str] = []
        total_distance = 0.0
        total_time = 0.0
        road_risk = 0.0
        contains_impassable = False

        for left, right in zip(path, path[1:]):
            edge = graph[left][right]
            total_distance += float(edge["weight"])
            total_time += float(edge.get("travel_time_min", edge["weight"]))
            road_risk += float(edge.get("risk_score", 0.0))
            used_roads.append(edge["road_id"])
            status = edge["status"]
            if status in self.skills["blocked_statuses"]:
                contains_impassable = True
                risk_flags.append(f"IMPASSABLE_ROAD_USED: {edge['road_id']}")
            if hazards_enabled and status in self.skills["review_statuses"]:
                risk_flags.append(f"{status.upper()}_ROAD: {edge['road_id']}")
            if hazards_enabled and edge.get("hazard"):
                risk_flags.append(f"HAZARD_EXPOSURE: {edge['road_id']} ({edge['hazard']})")

        safety_score = float(shelter_metadata.get("safety_score", 0.75))
        available_capacity = float(shelter_metadata.get("available_capacity", 0))
        distance_penalty = total_distance * 2.0
        time_penalty = total_time * 0.35
        road_risk_penalty = road_risk * 16.0
        hazard_penalty = len(risk_flags) * 4.0
        capacity_bonus = min(available_capacity / 20.0, 10.0)
        shelter_safety_bonus = safety_score * 18.0
        raw_score = 100.0 - distance_penalty - time_penalty - road_risk_penalty - hazard_penalty + capacity_bonus + shelter_safety_bonus
        score = round(max(0.0, min(100.0, raw_score)), 1)

        breakdown = {
            "distance_penalty": round(distance_penalty, 1),
            "time_penalty": round(time_penalty, 1),
            "road_risk_penalty": round(road_risk_penalty, 1),
            "hazard_penalty": round(hazard_penalty, 1),
            "capacity_bonus": round(capacity_bonus, 1),
            "shelter_safety_bonus": round(shelter_safety_bonus, 1),
        }
        explanation = (
            f"Score {score}: distance {total_distance:.1f}, travel time {total_time:.0f} min, "
            f"road risk {road_risk:.2f}, available shelter capacity {available_capacity:.0f}, "
            f"shelter safety {safety_score:.2f}."
        )
        return RouteAlternative(
            rank=0,
            path=path,
            total_distance=total_distance,
            total_time_min=total_time,
            used_roads=used_roads,
            risk_flags=risk_flags,
            score=score,
            score_breakdown=breakdown,
            explanation=explanation,
            contains_impassable=contains_impassable,
        )
