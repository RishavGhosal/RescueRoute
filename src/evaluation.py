from __future__ import annotations

from .schemas import Recommendation


def compute_metrics(recommendations: list[Recommendation]) -> dict[str, float]:
    if not recommendations:
        return {
            "blocked_road_violation_count": 0,
            "manifest_overweight_violations": 0,
            "human_review_percentage": 0.0,
            "route_safety_pass_rate": 0.0,
            "manifest_validity_rate": 0.0,
        }

    count = len(recommendations)
    blocked_road_violations = sum(1 for rec in recommendations if rec.route.contains_impassable)
    overweight_violations = sum(1 for rec in recommendations if not rec.manifest.valid)
    human_reviews = sum(1 for rec in recommendations if rec.human_review_required)
    route_passes = sum(1 for rec in recommendations if rec.route.path and not rec.route.contains_impassable)
    manifest_valid = sum(1 for rec in recommendations if rec.manifest.valid)

    return {
        "blocked_road_violation_count": blocked_road_violations,
        "manifest_overweight_violations": overweight_violations,
        "human_review_percentage": round((human_reviews / count) * 100, 1),
        "route_safety_pass_rate": round((route_passes / count) * 100, 1),
        "manifest_validity_rate": round((manifest_valid / count) * 100, 1),
    }


def build_safety_outcome_rows(recommendations: list[Recommendation]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for rec in recommendations:
        rows.append(
            {
                "scenario": rec.scenario,
                "destination_shelter": rec.destination_shelter,
                "vehicle_id": rec.vehicle_id,
                "safety_status": rec.safety_review.safety_status,
                "human_review_required": rec.human_review_required,
                "approval_status": rec.approval_status,
                "simulated_decision": rec.simulated_decision,
                "route_found": bool(rec.route.path),
                "route_path": " -> ".join(rec.route.path),
                "route_confidence": rec.route.confidence,
                "route_score": rec.route.score,
                "route_alternative_count": len(rec.route.alternate_routes),
                "contains_impassable": rec.route.contains_impassable,
                "manifest_valid": rec.manifest.valid,
                "manifest_total_weight_kg": rec.manifest.total_weight_kg,
                "remaining_capacity_kg": rec.manifest.remaining_capacity_kg,
                "lowest_report_confidence": rec.confidence_scores.get("lowest_report", 0.0),
                "risk_flags": "; ".join(rec.route.risk_flags),
                "safety_reasons": "; ".join(rec.safety_review.reasons),
                "safety_warnings": "; ".join(rec.safety_review.warnings),
                "unmet_request_count": len(rec.manifest.unmet_requests),
                "mcp_tool_call_count": len(rec.mcp_tool_calls),
            }
        )
    return rows
