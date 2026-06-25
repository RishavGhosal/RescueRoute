from src.agent_skills import AgentSkillRegistry, load_agent_skills
from src.orchestrator import RescueRouteOrchestrator
from src.signal_ingest_agent import SignalIngestAgent
from src.terrain_router_agent import TerrainRouterAgent


def test_agent_skill_config_loads_expected_agents():
    skills = load_agent_skills()

    assert set(skills) == {"signal_ingest", "terrain_router", "manifest", "safety_review"}
    assert skills["signal_ingest"]["request_items"]
    assert skills["safety_review"]["human_approval_required"] is True


def test_signal_ingest_uses_local_skill_config():
    skills = {
        "skill_name": "Custom signal skill",
        "known_locations": ["Custom Shelter"],
        "closure_keywords": ["closed"],
        "hazard_keywords": ["unstable"],
        "uncertainty_terms": ["maybe"],
        "supply_aliases": {"meal packs": "food"},
        "request_items": ["food"],
        "vehicle_payload_pattern": "max payload\\s+(\\d+)\\s*kg",
    }

    parsed = SignalIngestAgent(skills).run(
        [
            {
                "report_id": "R99",
                "text": "Custom Shelter needs 7 meal packs. Road maybe unstable.",
                "severity": 3,
                "confidence_hint": 0.9,
            }
        ]
    )[0]

    assert parsed.location == "Custom Shelter"
    assert parsed.report_type == "shelter_request"
    assert {"item": "food", "quantity": 7} in parsed.details["requests"]
    assert parsed.confidence == 0.6


def test_router_uses_local_blocked_status_skill():
    skills = {
        "skill_name": "Custom route skill",
        "blocked_statuses": ["closed"],
        "review_statuses": ["risky"],
        "base_confidence": 0.9,
        "risk_penalty": 0.2,
        "minimum_confidence": 0.4,
    }
    network = {
        "nodes": ["Supply Hub", "Shelter", "Detour"],
        "edges": [
            {"from": "Supply Hub", "to": "Shelter", "road_id": "Closed Road", "distance": 1, "status": "closed"},
            {"from": "Supply Hub", "to": "Detour", "road_id": "Open Road A", "distance": 2, "status": "open"},
            {"from": "Detour", "to": "Shelter", "road_id": "Open Road B", "distance": 2, "status": "open"},
        ],
    }

    route = TerrainRouterAgent(skills).run(network, "Supply Hub", "Shelter")

    assert "Closed Road" in route.avoided_roads
    assert route.path == ["Supply Hub", "Detour", "Shelter"]


def test_orchestrator_returns_skill_summary_with_recommendation():
    orchestrator = RescueRouteOrchestrator()

    recommendation = orchestrator.run_full_workflow("Flood Scenario", "Northview Shelter", "Truck A")

    assert recommendation.agent_skill_summary == AgentSkillRegistry().summary()
    assert {skill["agent"] for skill in recommendation.agent_skill_summary} == {
        "signal_ingest",
        "terrain_router",
        "manifest",
        "safety_review",
    }
