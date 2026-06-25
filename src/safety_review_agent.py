from __future__ import annotations

from typing import Any

from .agent_skills import AgentSkillRegistry
from .schemas import ManifestResult, RouteResult, SafetyReviewResult, StructuredReport


class SafetyReviewAgent:
    def __init__(self, skills: dict[str, Any] | None = None) -> None:
        self.skills = skills or AgentSkillRegistry().for_agent("safety_review")
        self.skill_name = self.skills["skill_name"]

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
        if route.contains_impassable or self._any_risk_term(route.risk_flags, self.skills["fail_risk_terms"]):
            failed = True
            reasons.append("Route includes a road marked impassable.")
        if manifest.total_weight_kg > vehicle_capacity_kg or not manifest.valid:
            failed = True
            reasons.append("Manifest exceeds vehicle payload capacity.")

        low_confidence_reports = [report.report_id for report in reports if report.confidence < confidence_threshold]
        if low_confidence_reports:
            reasons.append(f"{self.skills['low_confidence_reason']}: {', '.join(low_confidence_reports)}.")

        if route.confidence < confidence_threshold:
            reasons.append("Route confidence is below the selected safety threshold.")
        if self._any_risk_term(route.risk_flags, self.skills["review_risk_terms"]):
            reasons.append("Route includes uncertain or hazardous road status.")
        if manifest.unmet_requests:
            warnings.append("Some shelter requests could not fit within the selected vehicle capacity.")

        warnings.extend(route.risk_flags)
        status = "FAIL" if failed else ("REVIEW_REQUIRED" if reasons or warnings else "PASS")
        return SafetyReviewResult(
            safety_status=status,
            reasons=reasons,
            warnings=warnings,
            human_approval_required=bool(self.skills["human_approval_required"]),
        )

    def _any_risk_term(self, risk_flags: list[str], risk_terms: list[str]) -> bool:
        return any(term in flag for flag in risk_flags for term in risk_terms)
