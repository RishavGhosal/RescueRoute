from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from .evaluation import build_safety_outcome_rows, compute_metrics
from .orchestrator import RescueRouteOrchestrator
from .schemas import Recommendation


BundleFormat = Literal["json", "csv"]
DEFAULT_OUTPUT_DIR = Path("artifacts")


def run_mock_scenarios(
    confidence_threshold: float = 0.7,
    closures_enabled: bool = True,
    hazards_enabled: bool = True,
    orchestrator: RescueRouteOrchestrator | None = None,
) -> list[Recommendation]:
    runner = orchestrator or RescueRouteOrchestrator()
    recommendations: list[Recommendation] = []

    for scenario in runner.get_scenarios():
        recommendations.append(
            runner.run_full_workflow(
                scenario=scenario["scenario"],
                destination_shelter=scenario["default_shelter"],
                vehicle_id=scenario["default_vehicle"],
                confidence_threshold=confidence_threshold,
                closures_enabled=closures_enabled,
                hazards_enabled=hazards_enabled,
            )
        )

    return recommendations


def build_evidence_bundle(
    confidence_threshold: float = 0.7,
    closures_enabled: bool = True,
    hazards_enabled: bool = True,
    orchestrator: RescueRouteOrchestrator | None = None,
) -> dict[str, Any]:
    recommendations = run_mock_scenarios(
        confidence_threshold=confidence_threshold,
        closures_enabled=closures_enabled,
        hazards_enabled=hazards_enabled,
        orchestrator=orchestrator,
    )

    return {
        "metadata": {
            "artifact_name": "rescueroute_capstone_evidence_bundle",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "scenario_count": len(recommendations),
            "confidence_threshold": confidence_threshold,
            "closures_enabled": closures_enabled,
            "hazards_enabled": hazards_enabled,
            "educational_simulation_only": True,
            "real_world_action_taken": False,
        },
        "safety_constraints": {
            "human_approval_gate_required": True,
            "uses_only_local_mock_data": True,
            "keeps_uncertainty_visible": True,
            "validates_blocked_road_constraints": True,
            "validates_vehicle_capacity": True,
        },
        "metrics": compute_metrics(recommendations),
        "safety_outcomes": build_safety_outcome_rows(recommendations),
        "recommendations": [rec.model_dump(mode="json") for rec in recommendations],
    }


def infer_format(path: Path, requested_format: str | None) -> BundleFormat:
    if requested_format in {"json", "csv"}:
        return requested_format
    if path.suffix.lower() == ".csv":
        return "csv"
    return "json"


def default_output_path(output_format: BundleFormat) -> Path:
    return DEFAULT_OUTPUT_DIR / f"rescueroute_evidence_bundle.{output_format}"


def build_csv_rows(bundle: dict[str, Any]) -> list[dict[str, object]]:
    metric_columns = {f"metric_{key}": value for key, value in bundle["metrics"].items()}
    metadata_columns = {
        "artifact_name": bundle["metadata"]["artifact_name"],
        "scenario_count": bundle["metadata"]["scenario_count"],
        "educational_simulation_only": bundle["metadata"]["educational_simulation_only"],
        "real_world_action_taken": bundle["metadata"]["real_world_action_taken"],
    }
    return [{**metadata_columns, **metric_columns, **row} for row in bundle["safety_outcomes"]]


def write_evidence_bundle(
    output_path: Path | None = None,
    output_format: BundleFormat = "json",
    confidence_threshold: float = 0.7,
    closures_enabled: bool = True,
    hazards_enabled: bool = True,
) -> tuple[Path, dict[str, Any]]:
    path = output_path or default_output_path(output_format)
    path.parent.mkdir(parents=True, exist_ok=True)
    bundle = build_evidence_bundle(
        confidence_threshold=confidence_threshold,
        closures_enabled=closures_enabled,
        hazards_enabled=hazards_enabled,
    )

    if output_format == "json":
        path.write_text(json.dumps(bundle, indent=2), encoding="utf-8")
    elif output_format == "csv":
        rows = build_csv_rows(bundle)
        fieldnames = list(rows[0].keys()) if rows else []
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
    else:
        raise ValueError(f"Unsupported evidence bundle format: {output_format}")

    return path, bundle


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate a RescueRoute capstone evidence bundle.")
    parser.add_argument("--output", type=Path, default=None, help="Output file path. Defaults to artifacts/rescueroute_evidence_bundle.<format>.")
    parser.add_argument("--format", choices=["json", "csv"], default=None, help="Artifact format. Defaults to the output suffix, then json.")
    parser.add_argument("--confidence-threshold", type=float, default=0.7, help="Safety confidence threshold for all mock scenarios.")
    parser.add_argument("--disable-closures", action="store_true", help="Run without applying road closure constraints.")
    parser.add_argument("--disable-hazards", action="store_true", help="Run without applying hazard warnings.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    output_format = infer_format(args.output or Path(""), args.format)
    output_path = args.output or default_output_path(output_format)

    path, bundle = write_evidence_bundle(
        output_path=output_path,
        output_format=output_format,
        confidence_threshold=args.confidence_threshold,
        closures_enabled=not args.disable_closures,
        hazards_enabled=not args.disable_hazards,
    )
    metrics = bundle["metrics"]
    print(f"Wrote RescueRoute evidence bundle: {path}")
    print(
        "Metrics: "
        f"blocked_road_violations={metrics['blocked_road_violation_count']}, "
        f"manifest_overweight_violations={metrics['manifest_overweight_violations']}, "
        f"human_review_percentage={metrics['human_review_percentage']}%"
    )


if __name__ == "__main__":
    main()
