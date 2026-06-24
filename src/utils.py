from __future__ import annotations

from datetime import datetime

from .schemas import ApprovalRecord, ApprovalStatus, Recommendation


def build_approval_record(
    recommendation: Recommendation,
    approval_status: ApprovalStatus,
    simulated_decision: str,
    reviewer_notes: str,
) -> ApprovalRecord:
    return ApprovalRecord(
        timestamp=datetime.now(),
        scenario=recommendation.scenario,
        route_selected=recommendation.route.path,
        manifest_selected=[item.model_dump() for item in recommendation.manifest.selected_items],
        safety_status=recommendation.safety_review.safety_status,
        approval_status=approval_status,
        simulated_decision=simulated_decision,
        reviewer_notes=reviewer_notes,
    )
