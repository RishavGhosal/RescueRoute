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
