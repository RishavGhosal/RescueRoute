from __future__ import annotations

import argparse
import zipfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from .evidence_bundle import write_evidence_bundle
from .notebook_replay import write_notebook_run_export
from .orchestrator import RescueRouteOrchestrator


DEFAULT_EVIDENCE_JSON_PATH = Path("artifacts") / "rescueroute_evidence_bundle.json"
DEFAULT_EVIDENCE_CSV_PATH = Path("artifacts") / "rescueroute_evidence_bundle.csv"
DEFAULT_NOTEBOOK_RUN_PATH = Path("artifacts") / "rescueroute_notebook_run.json"
DEFAULT_EVIDENCE_SNAPSHOT_PATH = Path("submission") / "evidence_snapshot.md"
DEFAULT_ZIP_PATH = Path("RescueRoute_submission.zip")
DEFAULT_CONFIDENCE_THRESHOLD = 0.7

ROOT_PACKAGE_FILES = (
    "README.md",
    "requirements.txt",
    "app.py",
    "AGENTS.md",
    ".env.example",
)
PACKAGE_DIRECTORIES = ("src", "config", "data", "tests", "submission", "notebooks")
GENERATED_ARCHIVE_NAMES = {
    "artifacts/rescueroute_evidence_bundle.json",
    "artifacts/rescueroute_evidence_bundle.csv",
    "artifacts/rescueroute_notebook_run.json",
    "submission/evidence_snapshot.md",
}
SKIPPED_PACKAGE_PARTS = {
    "__pycache__",
    ".pytest_cache",
    ".pytest_tmp",
    ".mypy_cache",
    ".ruff_cache",
    ".ipynb_checkpoints",
}


@dataclass(frozen=True)
class PackageEntry:
    source: Path
    archive_name: str


def _format_bool(value: Any) -> str:
    if isinstance(value, bool):
        return str(value).lower()
    return str(value)


def _generated_date(metadata: dict[str, Any]) -> str:
    generated_at = metadata.get("generated_at_utc")
    if not generated_at:
        return "the current local rebuild"
    timestamp = str(generated_at).replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(timestamp)
    except ValueError:
        return generated_at
    return f"{parsed.strftime('%B')} {parsed.day}, {parsed.year}"


def render_evidence_snapshot(bundle: dict[str, Any]) -> str:
    metadata = bundle["metadata"]
    metrics = bundle["metrics"]
    outcomes = bundle["safety_outcomes"]

    outcome_rows = "\n".join(
        "| {scenario} | {safety_status} | {route_found} | {contains_impassable} | {manifest_valid} | {calls} |".format(
            scenario=row["scenario"],
            safety_status=row["safety_status"],
            route_found=_format_bool(row["route_found"]),
            contains_impassable=_format_bool(row["contains_impassable"]),
            manifest_valid=_format_bool(row["manifest_valid"]),
            calls=row["mcp_tool_call_count"],
        )
        for row in outcomes
    )

    return f"""# Evidence Snapshot

Generated on {_generated_date(metadata)} from local mock data using `python -m src.final_submission`.

## Bundle Metadata

| Field | Value |
| --- | --- |
| Artifact name | `{metadata["artifact_name"]}` |
| Scenario count | {metadata["scenario_count"]} |
| Confidence threshold | {metadata["confidence_threshold"]} |
| Closures enabled | {_format_bool(metadata["closures_enabled"])} |
| Hazards enabled | {_format_bool(metadata["hazards_enabled"])} |
| Educational simulation only | {_format_bool(metadata["educational_simulation_only"])} |
| Real-world action taken | {_format_bool(metadata["real_world_action_taken"])} |

## Aggregate Metrics

| Metric | Value |
| --- | ---: |
| Blocked-road violations | {metrics["blocked_road_violation_count"]} |
| Manifest overweight violations | {metrics["manifest_overweight_violations"]} |
| Human review percentage | {metrics["human_review_percentage"]}% |
| Route safety pass rate | {metrics["route_safety_pass_rate"]}% |
| Manifest validity rate | {metrics["manifest_validity_rate"]}% |

## Scenario Outcomes

| Scenario | Safety status | Route found | Contains impassable road | Manifest valid | MCP tool calls |
| --- | --- | --- | --- | --- | ---: |
{outcome_rows}

## Interpretation

The evidence bundle shows that RescueRoute can run every included mock scenario through the local orchestrated agent workflow while preserving the core safety rules: avoid impassable routes, keep manifests within capacity, and require human review in every case.

These metrics are evidence of simulation behavior only. They are not field validation, emergency-response validation, or production certification.
"""


def write_evidence_snapshot(bundle: dict[str, Any], output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(render_evidence_snapshot(bundle), encoding="utf-8")
    return output_path


def _assert_simulation_only(bundle: dict[str, Any], notebook_artifact: dict[str, Any]) -> None:
    if bundle["metadata"].get("educational_simulation_only") is not True:
        raise ValueError("Evidence bundle must be marked educational_simulation_only=true.")
    if bundle["metadata"].get("real_world_action_taken") is not False:
        raise ValueError("Evidence bundle must keep real_world_action_taken=false.")
    if not all(row["human_review_required"] is True for row in bundle["safety_outcomes"]):
        raise ValueError("All evidence outcomes must require human review.")
    if not all(row["approval_status"] == "PENDING_HUMAN_REVIEW" for row in bundle["safety_outcomes"]):
        raise ValueError("All evidence outcomes must remain pending human review.")
    if not all(row["simulated_decision"] is None for row in bundle["safety_outcomes"]):
        raise ValueError("Final submission cannot pre-fill simulated decisions.")
    if notebook_artifact["metadata"].get("real_world_action_taken") is not False:
        raise ValueError("Notebook replay artifact must keep real_world_action_taken=false.")
    if notebook_artifact["safety_constraints"].get("human_approval_gate_required") is not True:
        raise ValueError("Notebook replay artifact must preserve the human approval gate.")


def _default_notebook_recommendation(
    confidence_threshold: float,
    closures_enabled: bool,
    hazards_enabled: bool,
) -> Any:
    orchestrator = RescueRouteOrchestrator()
    scenarios = orchestrator.get_scenarios()
    if not scenarios:
        raise ValueError("No mock scenarios are available for notebook replay export.")
    scenario = scenarios[0]
    return orchestrator.run_full_workflow(
        scenario=scenario["scenario"],
        destination_shelter=scenario["default_shelter"],
        vehicle_id=scenario["default_vehicle"],
        confidence_threshold=confidence_threshold,
        closures_enabled=closures_enabled,
        hazards_enabled=hazards_enabled,
    )


def _should_skip_path(path: Path) -> bool:
    return any(part in SKIPPED_PACKAGE_PARTS for part in path.parts)


def _archive_name(path: Path, project_root: Path) -> str:
    return path.relative_to(project_root).as_posix()


def build_package_entries(
    project_root: Path,
    generated_paths: dict[str, Path],
) -> list[PackageEntry]:
    entries: list[PackageEntry] = []

    for relative_file in ROOT_PACKAGE_FILES:
        path = project_root / relative_file
        if path.exists():
            entries.append(PackageEntry(path, relative_file))

    for relative_dir in PACKAGE_DIRECTORIES:
        directory = project_root / relative_dir
        if not directory.exists():
            continue
        for path in sorted(item for item in directory.rglob("*") if item.is_file()):
            if _should_skip_path(path):
                continue
            archive_name = _archive_name(path, project_root)
            if archive_name in GENERATED_ARCHIVE_NAMES:
                continue
            entries.append(PackageEntry(path, archive_name))

    for archive_name, path in generated_paths.items():
        entries.append(PackageEntry(path, archive_name))

    return sorted(entries, key=lambda entry: entry.archive_name)


def rebuild_zip(
    output_path: Path,
    project_root: Path,
    generated_paths: dict[str, Path],
) -> Path:
    entries = build_package_entries(project_root, generated_paths)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for entry in entries:
            archive.write(entry.source, entry.archive_name)
    return output_path


def rebuild_submission_package(
    project_root: Path = Path("."),
    evidence_json_path: Path = DEFAULT_EVIDENCE_JSON_PATH,
    evidence_csv_path: Path = DEFAULT_EVIDENCE_CSV_PATH,
    notebook_run_path: Path = DEFAULT_NOTEBOOK_RUN_PATH,
    evidence_snapshot_path: Path = DEFAULT_EVIDENCE_SNAPSHOT_PATH,
    zip_path: Path = DEFAULT_ZIP_PATH,
    confidence_threshold: float = DEFAULT_CONFIDENCE_THRESHOLD,
    closures_enabled: bool = True,
    hazards_enabled: bool = True,
) -> dict[str, Path]:
    project_root = project_root.resolve()
    evidence_json_path = (project_root / evidence_json_path).resolve() if not evidence_json_path.is_absolute() else evidence_json_path
    evidence_csv_path = (project_root / evidence_csv_path).resolve() if not evidence_csv_path.is_absolute() else evidence_csv_path
    notebook_run_path = (project_root / notebook_run_path).resolve() if not notebook_run_path.is_absolute() else notebook_run_path
    evidence_snapshot_path = (
        (project_root / evidence_snapshot_path).resolve()
        if not evidence_snapshot_path.is_absolute()
        else evidence_snapshot_path
    )
    zip_path = (project_root / zip_path).resolve() if not zip_path.is_absolute() else zip_path

    _, bundle = write_evidence_bundle(
        output_path=evidence_json_path,
        output_format="json",
        confidence_threshold=confidence_threshold,
        closures_enabled=closures_enabled,
        hazards_enabled=hazards_enabled,
    )
    write_evidence_bundle(
        output_path=evidence_csv_path,
        output_format="csv",
        confidence_threshold=confidence_threshold,
        closures_enabled=closures_enabled,
        hazards_enabled=hazards_enabled,
    )
    recommendation = _default_notebook_recommendation(
        confidence_threshold=confidence_threshold,
        closures_enabled=closures_enabled,
        hazards_enabled=hazards_enabled,
    )
    _, notebook_artifact = write_notebook_run_export(
        recommendation=recommendation,
        output_path=notebook_run_path,
        confidence_threshold=confidence_threshold,
        closures_enabled=closures_enabled,
        hazards_enabled=hazards_enabled,
    )
    _assert_simulation_only(bundle, notebook_artifact)
    write_evidence_snapshot(bundle, evidence_snapshot_path)
    rebuild_zip(
        output_path=zip_path,
        project_root=project_root,
        generated_paths={
            "artifacts/rescueroute_evidence_bundle.json": evidence_json_path,
            "artifacts/rescueroute_evidence_bundle.csv": evidence_csv_path,
            "artifacts/rescueroute_notebook_run.json": notebook_run_path,
            "submission/evidence_snapshot.md": evidence_snapshot_path,
        },
    )

    return {
        "evidence_json": evidence_json_path,
        "evidence_csv": evidence_csv_path,
        "notebook_run": notebook_run_path,
        "evidence_snapshot": evidence_snapshot_path,
        "zip": zip_path,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Rebuild the RescueRoute final Kaggle submission artifacts.")
    parser.add_argument("--confidence-threshold", type=float, default=DEFAULT_CONFIDENCE_THRESHOLD)
    parser.add_argument("--disable-closures", action="store_true", help="Run without applying road closure constraints.")
    parser.add_argument("--disable-hazards", action="store_true", help="Run without applying hazard warnings.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    outputs = rebuild_submission_package(
        confidence_threshold=args.confidence_threshold,
        closures_enabled=not args.disable_closures,
        hazards_enabled=not args.disable_hazards,
    )
    print("Rebuilt RescueRoute final submission artifacts:")
    for label, path in outputs.items():
        print(f"- {label}: {path}")


if __name__ == "__main__":
    main()
