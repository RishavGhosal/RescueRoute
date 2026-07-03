import json
import zipfile

from src.final_submission import rebuild_submission_package, render_evidence_snapshot
from src.evidence_bundle import build_evidence_bundle


def test_render_evidence_snapshot_preserves_simulation_framing():
    bundle = build_evidence_bundle()
    snapshot = render_evidence_snapshot(bundle)

    assert "python -m src.final_submission" in snapshot
    assert "Educational simulation only | true" in snapshot
    assert "Real-world action taken | false" in snapshot
    assert "Human review percentage | 100.0%" in snapshot
    assert "These metrics are evidence of simulation behavior only." in snapshot


def test_rebuild_submission_package_refreshes_artifacts_and_zip(tmp_path):
    outputs = rebuild_submission_package(
        evidence_json_path=tmp_path / "rescueroute_evidence_bundle.json",
        evidence_csv_path=tmp_path / "rescueroute_evidence_bundle.csv",
        notebook_run_path=tmp_path / "rescueroute_notebook_run.json",
        evidence_snapshot_path=tmp_path / "evidence_snapshot.md",
        zip_path=tmp_path / "RescueRoute_submission.zip",
    )

    evidence = json.loads(outputs["evidence_json"].read_text(encoding="utf-8"))
    notebook_run = json.loads(outputs["notebook_run"].read_text(encoding="utf-8"))
    snapshot = outputs["evidence_snapshot"].read_text(encoding="utf-8")

    assert evidence["metadata"]["educational_simulation_only"] is True
    assert evidence["metadata"]["real_world_action_taken"] is False
    assert all(row["human_review_required"] is True for row in evidence["safety_outcomes"])
    assert all(row["approval_status"] == "PENDING_HUMAN_REVIEW" for row in evidence["safety_outcomes"])
    assert all(row["simulated_decision"] is None for row in evidence["safety_outcomes"])
    assert notebook_run["safety_constraints"]["human_approval_gate_required"] is True
    assert notebook_run["metadata"]["real_world_action_taken"] is False
    assert "Generated on" in snapshot

    with zipfile.ZipFile(outputs["zip"]) as archive:
        names = set(archive.namelist())

    assert {
        "README.md",
        "src/final_submission.py",
        "notebooks/rescueroute_kaggle_starter.ipynb",
        "artifacts/rescueroute_evidence_bundle.json",
        "artifacts/rescueroute_evidence_bundle.csv",
        "artifacts/rescueroute_notebook_run.json",
        "submission/evidence_snapshot.md",
    }.issubset(names)
