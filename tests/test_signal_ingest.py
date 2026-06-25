from src.signal_ingest_agent import SignalIngestAgent


def test_road_closure_report_parsed_to_schema():
    reports = [{"report_id": "R1", "text": "Pine Bridge is washed out. Avoid all traffic.", "severity": 5, "confidence_hint": 0.92}]

    parsed = SignalIngestAgent().run(reports)[0]

    assert parsed.report_type == "road_closure"
    assert parsed.location == "Pine Bridge"
    assert parsed.details["status"] == "impassable"


def test_shelter_request_report_parsed_to_schema():
    reports = [{"report_id": "R2", "text": "Northview Shelter needs 12 water bottles and 5 blankets.", "severity": 4, "confidence_hint": 0.9}]

    parsed = SignalIngestAgent().run(reports)[0]

    assert parsed.report_type == "shelter_request"
    assert {"item": "water", "quantity": 12} in parsed.details["requests"]
    assert {"item": "blankets", "quantity": 5} in parsed.details["requests"]


def test_low_confidence_report_is_flagged():
    reports = [{"report_id": "R3", "text": "Water may be rising near River Road; status uncertain.", "severity": 3, "confidence_hint": 0.8}]

    parsed = SignalIngestAgent().run(reports)[0]

    assert parsed.confidence < 0.7


def test_new_supply_aliases_are_parsed_case_insensitively():
    reports = [{"report_id": "R4", "text": "Ridge Shelter needs 12 N95 masks and 3 oxygen kits.", "severity": 4, "confidence_hint": 0.9}]

    parsed = SignalIngestAgent().run(reports)[0]

    assert {"item": "N95 masks", "quantity": 12} in parsed.details["requests"]
    assert {"item": "oxygen kits", "quantity": 3} in parsed.details["requests"]
