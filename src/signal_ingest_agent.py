from __future__ import annotations

import re
from typing import Any

from .agent_skills import AgentSkillRegistry
from .schemas import StructuredReport


class SignalIngestAgent:
    def __init__(self, skills: dict[str, Any] | None = None) -> None:
        self.skills = skills or AgentSkillRegistry().for_agent("signal_ingest")
        self.skill_name = self.skills["skill_name"]

    def run(self, reports: list[dict[str, Any]]) -> list[StructuredReport]:
        return [self._parse_report(report) for report in reports]

    def _parse_report(self, report: dict[str, Any]) -> StructuredReport:
        text = report["text"]
        lowered = text.lower()
        report_type = "general_update"
        details: dict[str, Any] = {}

        if any(token in lowered for token in self.skills["closure_keywords"]):
            report_type = "road_closure"
            details["status"] = "impassable"
        if any(token in lowered for token in self.skills["hazard_keywords"]):
            report_type = "hazard_warning" if report_type == "general_update" else report_type
            details["hazard_status"] = "uncertain" if self._contains_uncertainty(lowered) else "reported"
        if "shelter" in lowered and "needs" in lowered:
            report_type = "shelter_request"
            details["requests"] = self._extract_supply_requests(text)
        if "max payload" in lowered:
            report_type = "vehicle_update"
            match = re.search(self.skills["vehicle_payload_pattern"], lowered)
            if match:
                details["max_payload_kg"] = int(match.group(1))

        confidence = float(report.get("confidence_hint", 0.75))
        if self._contains_uncertainty(lowered):
            confidence = min(confidence, 0.6)

        return StructuredReport(
            report_id=report["report_id"],
            report_type=report_type,
            location=self._extract_location(text),
            details=details,
            severity=int(report.get("severity", 3)),
            confidence=confidence,
            source_text=text,
        )

    def _extract_location(self, text: str) -> str:
        lowered = text.lower()
        for location in self.skills["known_locations"]:
            if location.lower() in lowered:
                return location

        shelter_match = re.search(r"Shelter\s+([A-Z][A-Za-z ]+)", text)
        if shelter_match:
            return shelter_match.group(1).strip()
        return "Unknown"

    def _extract_supply_requests(self, text: str) -> list[dict[str, Any]]:
        requests: list[dict[str, Any]] = []
        normalized = text.lower()
        for alias, canonical in self.skills["supply_aliases"].items():
            normalized = normalized.replace(alias, canonical)

        item_names = self.skills["request_items"]
        for item in item_names:
            pattern = rf"(\d+)\s+{re.escape(item)}"
            match = re.search(pattern, normalized, flags=re.IGNORECASE)
            if match:
                requests.append({"item": item, "quantity": int(match.group(1))})
            elif item.lower() in normalized:
                requests.append({"item": item, "quantity": 1})
        return requests

    def _contains_uncertainty(self, lowered_text: str) -> bool:
        return any(term in lowered_text for term in self.skills["uncertainty_terms"])
