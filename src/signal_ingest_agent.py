from __future__ import annotations

import re
from typing import Any

from .schemas import StructuredReport


class SignalIngestAgent:
    KNOWN_LOCATIONS = [
        "Pine Bridge",
        "Northview Shelter",
        "River Road",
        "Route C",
        "Ridge Shelter",
        "Old Mill Overpass",
        "East Gym Shelter",
        "Harbor Road",
        "Supply Hub",
    ]

    def run(self, reports: list[dict[str, Any]]) -> list[StructuredReport]:
        return [self._parse_report(report) for report in reports]

    def _parse_report(self, report: dict[str, Any]) -> StructuredReport:
        text = report["text"]
        lowered = text.lower()
        report_type = "general_update"
        details: dict[str, Any] = {}

        if any(token in lowered for token in ["washed out", "impassable", "blocked", "closed", "avoid"]):
            report_type = "road_closure"
            details["status"] = "impassable"
        if any(token in lowered for token in ["fire", "smoke", "aftershock", "uncertain", "rising"]):
            report_type = "hazard_warning" if report_type == "general_update" else report_type
            details["hazard_status"] = "uncertain" if "uncertain" in lowered or "may be" in lowered else "reported"
        if "shelter" in lowered and "needs" in lowered:
            report_type = "shelter_request"
            details["requests"] = self._extract_supply_requests(text)
        if "max payload" in lowered:
            report_type = "vehicle_update"
            match = re.search(r"max payload\s+(\d+)\s*kg", lowered)
            if match:
                details["max_payload_kg"] = int(match.group(1))

        confidence = float(report.get("confidence_hint", 0.75))
        if "uncertain" in lowered or "may be" in lowered:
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
        for location in self.KNOWN_LOCATIONS:
            if location.lower() in lowered:
                return location

        shelter_match = re.search(r"Shelter\s+([A-Z][A-Za-z ]+)", text)
        if shelter_match:
            return shelter_match.group(1).strip()
        return "Unknown"

    def _extract_supply_requests(self, text: str) -> list[dict[str, Any]]:
        requests: list[dict[str, Any]] = []
        normalized = text.lower().replace("water bottles", "water").replace("battery packs", "batteries")
        item_names = ["water", "blankets", "insulin", "first aid kits", "baby formula", "batteries"]
        for item in item_names:
            pattern = rf"(\d+)\s+{re.escape(item)}"
            match = re.search(pattern, normalized)
            if match:
                requests.append({"item": item, "quantity": int(match.group(1))})
            elif item in normalized:
                requests.append({"item": item, "quantity": 1})
        return requests
