from src.orchestrator import RescueRouteOrchestrator
from src.schemas import ManifestResult, RouteResult, SafetyReviewResult, StructuredReport


class FakeMCPClient:
    def __init__(self):
        self.events = []
        self.tool_call_log = []

    def reset_log(self):
        self.tool_call_log.clear()

    def _record(self, name):
        self.events.append(f"mcp:{name}")
        self.tool_call_log.append(f"[MCP] {name} called")

    def get_emergency_reports(self, scenario):
        self._record("get_emergency_reports")
        return [{"report_id": "R1", "text": "Shelter Test Shelter needs 10 water bottles.", "severity": 3, "confidence_hint": 0.9}]

    def get_road_network(self, scenario):
        self._record("get_road_network")
        return {"nodes": ["Supply Hub", "Test Shelter"], "edges": []}

    def get_road_closures(self, scenario):
        self._record("get_road_closures")
        return []

    def get_hazard_zones(self, scenario):
        self._record("get_hazard_zones")
        return []

    def get_vehicle_status(self, vehicle_id, scenario=None):
        self._record("get_vehicle_status")
        return {"vehicle_id": vehicle_id, "start_location": "Supply Hub", "max_payload_kg": 100}

    def get_shelters(self, scenario=None):
        self._record("get_shelters")
        return [{"shelter_id": "Test Shelter", "available_capacity": 50, "safety_score": 0.9}]

    def get_shelter(self, shelter_id, scenario=None):
        self._record("get_shelter")
        return {"shelter_id": shelter_id, "capacity": 100, "available_capacity": 50, "safety_score": 0.9}

    def get_shelter_needs(self, shelter_id, scenario=None):
        self._record("get_shelter_needs")
        return [{"item": "water", "quantity": 10}]

    def get_supplies(self):
        self._record("get_supplies")
        return [{"item": "water", "unit": "bottle", "weight_kg": 1, "priority": 1}]


class FakeSignalAgent:
    def __init__(self, events):
        self.events = events

    def run(self, reports):
        self.events.append("agent:signal")
        return [
            StructuredReport(
                report_id="R1",
                report_type="shelter_request",
                location="Test Shelter",
                details={},
                severity=3,
                confidence=0.9,
                source_text=reports[0]["text"],
            )
        ]


class FakeRouterAgent:
    def __init__(self, events):
        self.events = events

    def run(self, **kwargs):
        self.events.append("agent:router")
        return RouteResult(
            path=["Supply Hub", "Test Shelter"],
            total_distance=1,
            score=95,
            used_roads=["Test Road"],
            confidence=0.95,
            explanation="Fake route",
        )


class FakeManifestAgent:
    def __init__(self, events):
        self.events = events

    def run(self, shelter_needs, supplies, vehicle_capacity_kg):
        self.events.append("agent:manifest")
        return ManifestResult(
            selected_items=[],
            total_weight_kg=0,
            remaining_capacity_kg=vehicle_capacity_kg,
            unmet_requests=[],
            explanation="Fake manifest",
            valid=True,
        )


class FakeSafetyAgent:
    def __init__(self, events):
        self.events = events

    def run(self, **kwargs):
        self.events.append("agent:safety")
        return SafetyReviewResult(safety_status="PASS", human_approval_required=True)


def test_orchestrator_calls_mcp_client_before_agents():
    client = FakeMCPClient()
    orchestrator = RescueRouteOrchestrator(
        mcp_client=client,
        signal_agent=FakeSignalAgent(client.events),
        router_agent=FakeRouterAgent(client.events),
        manifest_agent=FakeManifestAgent(client.events),
        safety_agent=FakeSafetyAgent(client.events),
    )

    orchestrator.run_full_workflow("Test Scenario", "Test Shelter", "Truck X")

    first_agent_index = min(i for i, event in enumerate(client.events) if event.startswith("agent:"))
    last_mcp_index = max(i for i, event in enumerate(client.events) if event.startswith("mcp:"))
    assert last_mcp_index < first_agent_index


def test_orchestrator_returns_complete_human_review_recommendation():
    orchestrator = RescueRouteOrchestrator()

    recommendation = orchestrator.run_full_workflow("Flood Scenario", "Northview Shelter", "Truck A")

    assert recommendation.route is not None
    assert recommendation.manifest is not None
    assert recommendation.safety_review is not None
    assert recommendation.warnings is not None
    assert recommendation.human_review_required is True
    assert recommendation.approval_status == "PENDING_HUMAN_REVIEW"
    assert recommendation.simulated_decision is None
    assert recommendation.agent_skill_summary
    assert "dispatched" not in recommendation.model_dump()
