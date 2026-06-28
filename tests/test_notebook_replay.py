from copy import deepcopy

import pytest

from src.notebook_replay import (
    load_notebook_run,
    replay_notebook_run,
    validate_notebook_run_export,
    write_notebook_run_export,
)
from src.orchestrator import RescueRouteOrchestrator


def test_notebook_run_export_round_trips_and_keeps_safety_constraints_visible(tmp_path):
    recommendation = RescueRouteOrchestrator().run_full_workflow(
        "Flood Scenario",
        "Northview Shelter",
        "Truck A",
        confidence_threshold=0.75,
    )

    path, artifact = write_notebook_run_export(
        recommendation,
        output_path=tmp_path / "rescueroute_notebook_run.json",
        confidence_threshold=0.75,
    )
    loaded = load_notebook_run(path)

    assert loaded["metadata"]["notebook_friendly"] is True
    assert loaded["metadata"]["educational_simulation_only"] is True
    assert loaded["metadata"]["real_world_action_taken"] is False
    assert loaded["run_request"] == artifact["run_request"]
    assert loaded["safety_constraints"] == {
        "educational_simulation_only": True,
        "human_approval_gate_required": True,
        "uses_only_local_mock_data": True,
        "keeps_uncertainty_visible": True,
        "validates_blocked_road_constraints": True,
        "validates_vehicle_capacity": True,
        "real_world_action_taken": False,
    }
    assert loaded["safety_outcome"]["human_review_required"] is True
    assert loaded["recommendation"]["approval_status"] == "PENDING_HUMAN_REVIEW"
    assert loaded["recommendation"]["simulated_decision"] is None


def test_notebook_run_replay_uses_saved_request_and_returns_pending_review():
    recommendation = RescueRouteOrchestrator().run_full_workflow(
        "Wildfire Scenario",
        "Ridge Shelter",
        "Van B",
        confidence_threshold=0.8,
    )
    _, artifact = write_notebook_run_export(
        recommendation,
        confidence_threshold=0.8,
        closures_enabled=True,
        hazards_enabled=True,
    )

    replayed = replay_notebook_run(artifact)

    assert replayed["run_request"] == artifact["run_request"]
    assert replayed["recommendation"]["scenario"] == "Wildfire Scenario"
    assert replayed["recommendation"]["human_review_required"] is True
    assert replayed["recommendation"]["approval_status"] == "PENDING_HUMAN_REVIEW"
    assert replayed["recommendation"]["simulated_decision"] is None
    assert replayed["safety_outcome"]["mcp_tool_call_count"] > 0
    assert replayed["metadata"]["real_world_action_taken"] is False


def test_notebook_run_validation_rejects_real_world_action_flag():
    recommendation = RescueRouteOrchestrator().run_full_workflow("Flood Scenario", "Northview Shelter", "Truck A")
    _, artifact = write_notebook_run_export(recommendation)
    unsafe_artifact = deepcopy(artifact)
    unsafe_artifact["metadata"]["real_world_action_taken"] = True

    with pytest.raises(ValueError, match="real_world_action_taken=false"):
        validate_notebook_run_export(unsafe_artifact)


def test_notebook_run_validation_rejects_dispatch_operational_key():
    recommendation = RescueRouteOrchestrator().run_full_workflow("Flood Scenario", "Northview Shelter", "Truck A")
    _, artifact = write_notebook_run_export(recommendation)
    unsafe_artifact = deepcopy(artifact)
    unsafe_artifact["recommendation"]["dispatched"] = True

    with pytest.raises(ValueError, match="forbidden real-dispatch"):
        validate_notebook_run_export(unsafe_artifact)
