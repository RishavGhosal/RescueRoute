from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .evaluation import build_safety_outcome_rows
from .orchestrator import RescueRouteOrchestrator
from .schemas import ApprovalStatus, Recommendation


DEFAULT_NOTEBOOK_RUN_PATH = Path("artifacts") / "rescueroute_notebook_run.json"
NOTEBOOK_ARTIFACT_NAME = "rescueroute_kaggle_notebook_run"
NOTEBOOK_SCHEMA_VERSION = "1.0"
FORBIDDEN_OPERATIONAL_KEYS = {"dispatched", "dispatch_status", "real_dispatch_status"}


def _safety_constraints() -> dict[str, bool]:
    return {
        "educational_simulation_only": True,
        "human_approval_gate_required": True,
        "uses_only_local_mock_data": True,
        "keeps_uncertainty_visible": True,
        "validates_blocked_road_constraints": True,
        "validates_vehicle_capacity": True,
        "real_world_action_taken": False,
    }


def _contains_forbidden_operational_key(value: Any) -> bool:
    if isinstance(value, dict):
        for key, item in value.items():
            if str(key).lower() in FORBIDDEN_OPERATIONAL_KEYS:
                return True
            if _contains_forbidden_operational_key(item):
                return True
    elif isinstance(value, list):
        return any(_contains_forbidden_operational_key(item) for item in value)
    return False


def build_notebook_run_export(
    recommendation: Recommendation,
    confidence_threshold: float = 0.7,
    closures_enabled: bool = True,
    hazards_enabled: bool = True,
) -> dict[str, Any]:
    """Build a plain JSON-serializable artifact for Kaggle notebook review."""
    return {
        "metadata": {
            "artifact_name": NOTEBOOK_ARTIFACT_NAME,
            "schema_version": NOTEBOOK_SCHEMA_VERSION,
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "notebook_friendly": True,
            "educational_simulation_only": True,
            "real_world_action_taken": False,
        },
        "run_request": {
            "scenario": recommendation.scenario,
            "destination_shelter": recommendation.destination_shelter,
            "vehicle_id": recommendation.vehicle_id,
            "confidence_threshold": confidence_threshold,
            "closures_enabled": closures_enabled,
            "hazards_enabled": hazards_enabled,
        },
        "safety_constraints": _safety_constraints(),
        "safety_outcome": build_safety_outcome_rows([recommendation])[0],
        "recommendation": recommendation.model_dump(mode="json"),
    }


def validate_notebook_run_export(artifact: dict[str, Any]) -> None:
    metadata = artifact.get("metadata", {})
    constraints = artifact.get("safety_constraints", {})
    recommendation = artifact.get("recommendation", {})

    if metadata.get("artifact_name") != NOTEBOOK_ARTIFACT_NAME:
        raise ValueError("Notebook artifact_name is not recognized.")
    if metadata.get("educational_simulation_only") is not True:
        raise ValueError("Notebook artifact must be marked educational_simulation_only=true.")
    if metadata.get("real_world_action_taken") is not False:
        raise ValueError("Notebook artifact must keep real_world_action_taken=false.")
    if constraints.get("human_approval_gate_required") is not True:
        raise ValueError("Notebook artifact must preserve the human approval gate.")
    if constraints.get("validates_blocked_road_constraints") is not True:
        raise ValueError("Notebook artifact must keep blocked-road validation visible.")
    if constraints.get("validates_vehicle_capacity") is not True:
        raise ValueError("Notebook artifact must keep vehicle-capacity validation visible.")
    if recommendation.get("human_review_required") is not True:
        raise ValueError("Imported recommendation must still require human review.")
    if recommendation.get("approval_status") not in ApprovalStatus.__args__:
        raise ValueError("Imported recommendation has an unsupported approval_status.")
    if _contains_forbidden_operational_key(artifact):
        raise ValueError("Notebook artifact contains a forbidden real-dispatch operational key.")


def write_notebook_run_export(
    recommendation: Recommendation,
    output_path: Path | None = None,
    confidence_threshold: float = 0.7,
    closures_enabled: bool = True,
    hazards_enabled: bool = True,
) -> tuple[Path, dict[str, Any]]:
    path = output_path or DEFAULT_NOTEBOOK_RUN_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    artifact = build_notebook_run_export(
        recommendation=recommendation,
        confidence_threshold=confidence_threshold,
        closures_enabled=closures_enabled,
        hazards_enabled=hazards_enabled,
    )
    validate_notebook_run_export(artifact)
    path.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
    return path, artifact


def load_notebook_run(path: str | Path) -> dict[str, Any]:
    artifact = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_notebook_run_export(artifact)
    return artifact


def replay_notebook_run(
    artifact: dict[str, Any],
    orchestrator: RescueRouteOrchestrator | None = None,
) -> dict[str, Any]:
    validate_notebook_run_export(artifact)
    request = artifact["run_request"]
    runner = orchestrator or RescueRouteOrchestrator()
    recommendation = runner.run_full_workflow(
        scenario=request["scenario"],
        destination_shelter=request["destination_shelter"],
        vehicle_id=request["vehicle_id"],
        confidence_threshold=request.get("confidence_threshold", 0.7),
        closures_enabled=request.get("closures_enabled", True),
        hazards_enabled=request.get("hazards_enabled", True),
    )
    replayed = build_notebook_run_export(
        recommendation=recommendation,
        confidence_threshold=request.get("confidence_threshold", 0.7),
        closures_enabled=request.get("closures_enabled", True),
        hazards_enabled=request.get("hazards_enabled", True),
    )
    replayed["metadata"]["replayed_from_generated_at_utc"] = artifact["metadata"]["generated_at_utc"]
    validate_notebook_run_export(replayed)
    return replayed
