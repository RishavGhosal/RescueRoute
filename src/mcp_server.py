from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def _read_json(filename: str) -> Any:
    with (DATA_DIR / filename).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _read_csv(filename: str) -> list[dict[str, str]]:
    with (DATA_DIR / filename).open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def get_scenarios() -> list[dict[str, Any]]:
    return _read_json("scenarios.json")


def get_road_network(scenario: str) -> dict[str, Any]:
    return _read_json("road_network.json")[scenario]


def get_road_closures(scenario: str) -> list[dict[str, Any]]:
    network = get_road_network(scenario)
    return [edge for edge in network["edges"] if edge["status"] == "impassable"]


def get_hazard_zones(scenario: str) -> list[dict[str, Any]]:
    network = get_road_network(scenario)
    return [
        edge
        for edge in network["edges"]
        if edge["status"] in {"hazardous", "uncertain"} or edge.get("hazard")
    ]


def get_vehicle_status(vehicle_id: str, scenario: str | None = None) -> dict[str, Any]:
    rows = _read_csv("vehicles.csv")
    for row in rows:
        if row["vehicle_id"] == vehicle_id and (scenario is None or row["scenario"] == scenario):
            return {
                **row,
                "max_payload_kg": float(row["max_payload_kg"]),
            }
    raise KeyError(f"Unknown vehicle: {vehicle_id}")


def get_shelter_needs(shelter_id: str, scenario: str | None = None) -> list[dict[str, Any]]:
    rows = _read_csv("shelter_needs.csv")
    needs: list[dict[str, Any]] = []
    for row in rows:
        if row["shelter_id"] == shelter_id and (scenario is None or row["scenario"] == scenario):
            needs.append({**row, "quantity": int(row["quantity"])})
    return needs


def get_emergency_reports(scenario: str) -> list[dict[str, Any]]:
    return _read_json("emergency_reports.json")[scenario]


def get_supplies() -> list[dict[str, Any]]:
    return [
        {
            **row,
            "weight_kg": float(row["weight_kg"]),
            "priority": int(row["priority"]),
        }
        for row in _read_csv("supplies.csv")
    ]
