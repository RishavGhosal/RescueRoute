from __future__ import annotations

from .schemas import ManifestResult, RouteResult, SafetyReviewResult, StructuredReport


class SafetyReviewAgent:
    def run(
        self,
        route: RouteResult,
        manifest: ManifestResult,
        reports: list[StructuredReport],
        vehicle_capacity_kg: float,
        confidence_threshold: float,
    ) -> SafetyReviewResult:
        reasons: list[str] = []
        warnings: list[str] = []
        failed = False

        if not route.path:
            failed = True
            reasons.append("No verified safe route is available.")
        if route.contains_impassable or any("IMPASSABLE" in flag for flag in route.risk_flags):
            failed = True
            reasons.append("Route includes a road marked impassable.")
        if manifest.total_weight_kg > vehicle_capacity_kg or not manifest.valid:
            failed = True
            reasons.append("Manifest exceeds vehicle payload capacity.")

        low_confidence_reports = [report.report_id for report in reports if report.confidence < confidence_threshold]
        if low_confidence_reports:
            reasons.append(f"Low-confidence reports require review: {', '.join(low_confidence_reports)}.")

        if route.confidence < confidence_threshold:
            reasons.append("Route confidence is below the selected safety threshold.")
        if any("UNCERTAIN" in flag or "HAZARDOUS" in flag for flag in route.risk_flags):
            reasons.append("Route includes uncertain or hazardous road status.")
        if manifest.unmet_requests:
            warnings.append("Some shelter requests could not fit within the selected vehicle capacity.")

        warnings.extend(route.risk_flags)
        status = "FAIL" if failed else ("REVIEW_REQUIRED" if reasons or warnings else "PASS")
        return SafetyReviewResult(
            safety_status=status,
            reasons=reasons,
            warnings=warnings,
            human_approval_required=True,
        )
