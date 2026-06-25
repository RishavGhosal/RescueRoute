import csv
import json

from src.evidence_bundle import build_evidence_bundle, write_evidence_bundle


def test_evidence_bundle_runs_all_mock_scenarios_and_preserves_safety_gate():
    bundle = build_evidence_bundle()

    assert bundle["metadata"]["scenario_count"] == 4
    assert bundle["metadata"]["educational_simulation_only"] is True
    assert bundle["metadata"]["real_world_action_taken"] is False
    assert set(bundle["metrics"]) == {
        "blocked_road_violation_count",
        "manifest_overweight_violations",
        "human_review_percentage",
        "route_safety_pass_rate",
        "manifest_validity_rate",
    }
    assert len(bundle["safety_outcomes"]) == 4
    assert all(row["human_review_required"] is True for row in bundle["safety_outcomes"])
    assert all(row["approval_status"] == "PENDING_HUMAN_REVIEW" for row in bundle["safety_outcomes"])
    assert all(row["simulated_decision"] is None for row in bundle["safety_outcomes"])
    assert all(rec["simulated_decision"] is None for rec in bundle["recommendations"])


def test_write_evidence_bundle_json_and_csv(tmp_path):
    json_path, json_bundle = write_evidence_bundle(tmp_path / "bundle.json", "json")
    csv_path, _ = write_evidence_bundle(tmp_path / "bundle.csv", "csv")

    assert json.loads(json_path.read_text(encoding="utf-8"))["metrics"] == json_bundle["metrics"]

    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    assert len(rows) == 4
    assert {
        "scenario",
        "safety_status",
        "approval_status",
        "route_found",
        "route_score",
        "metric_blocked_road_violation_count",
        "metric_human_review_percentage",
    }.issubset(rows[0])
