from src.schemas import ManifestResult, RouteResult, StructuredReport
from src.safety_review_agent import SafetyReviewAgent


def test_route_with_impassable_road_fails():
    route = RouteResult(
        path=["A", "B"],
        total_distance=1,
        used_roads=["Blocked Road"],
        risk_flags=["IMPASSABLE_ROAD_USED: Blocked Road"],
        confidence=0.2,
        explanation="Unsafe",
        contains_impassable=True,
    )
    manifest = ManifestResult(selected_items=[], total_weight_kg=0, remaining_capacity_kg=10, explanation="", valid=True)

    review = SafetyReviewAgent().run(route, manifest, [], vehicle_capacity_kg=10, confidence_threshold=0.7)

    assert review.safety_status == "FAIL"


def test_overweight_manifest_fails():
    route = RouteResult(path=["A", "B"], total_distance=1, confidence=0.9, explanation="Safe")
    manifest = ManifestResult(selected_items=[], total_weight_kg=12, remaining_capacity_kg=-2, explanation="", valid=False)

    review = SafetyReviewAgent().run(route, manifest, [], vehicle_capacity_kg=10, confidence_threshold=0.7)

    assert review.safety_status == "FAIL"


def test_low_confidence_data_triggers_human_review():
    route = RouteResult(path=["A", "B"], total_distance=1, confidence=0.9, explanation="Safe")
    manifest = ManifestResult(selected_items=[], total_weight_kg=0, remaining_capacity_kg=10, explanation="", valid=True)
    reports = [
        StructuredReport(
            report_id="R1",
            report_type="hazard_warning",
            location="Road",
            details={},
            severity=3,
            confidence=0.4,
            source_text="Status uncertain.",
        )
    ]

    review = SafetyReviewAgent().run(route, manifest, reports, vehicle_capacity_kg=10, confidence_threshold=0.7)

    assert review.safety_status == "REVIEW_REQUIRED"
    assert review.human_approval_required is True


def test_human_approval_is_always_required():
    route = RouteResult(path=["A", "B"], total_distance=1, confidence=0.9, explanation="Safe")
    manifest = ManifestResult(selected_items=[], total_weight_kg=0, remaining_capacity_kg=10, explanation="", valid=True)

    review = SafetyReviewAgent().run(route, manifest, [], vehicle_capacity_kg=10, confidence_threshold=0.7)

    assert review.human_approval_required is True
