from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from src.evaluation import compute_metrics
from src.mcp_server import DATA_DIR
from src.orchestrator import RescueRouteOrchestrator
from src.utils import build_approval_record


DISCLAIMER = (
    "This is a simulated decision-support prototype for educational purposes only. "
    "It is not intended for real emergency response, real routing, or real dispatch decisions."
)


@st.cache_data
def load_static_data():
    scenarios = json.loads((DATA_DIR / "scenarios.json").read_text(encoding="utf-8"))
    vehicles = pd.read_csv(DATA_DIR / "vehicles.csv")
    shelter_needs = pd.read_csv(DATA_DIR / "shelter_needs.csv")
    reports = json.loads((DATA_DIR / "emergency_reports.json").read_text(encoding="utf-8"))
    return scenarios, vehicles, shelter_needs, reports


def get_orchestrator() -> RescueRouteOrchestrator:
    if "orchestrator" not in st.session_state:
        st.session_state.orchestrator = RescueRouteOrchestrator()
    return st.session_state.orchestrator


def show_mcp_log(logs: list[str]) -> None:
    st.subheader("MCP Tool Call Log")
    st.caption("Local mock MCP-style tools only. No real emergency APIs or external services are called.")
    if logs:
        for entry in logs:
            st.code(entry, language=None)
    else:
        st.info("No mock MCP tool calls have been recorded for this run yet.")


def main() -> None:
    st.set_page_config(page_title="RescueRoute", layout="wide")
    scenarios, vehicles, shelter_needs, raw_reports = load_static_data()
    orchestrator = get_orchestrator()

    if "recommendations" not in st.session_state:
        st.session_state.recommendations = []
    if "approval_log" not in st.session_state:
        st.session_state.approval_log = []

    st.title("RescueRoute: Crisis Logistics Decision-Support Agent")
    st.warning(DISCLAIMER)

    scenario_names = [scenario["scenario"] for scenario in scenarios]
    scenario = st.sidebar.selectbox("Select scenario", scenario_names)
    scenario_meta = next(item for item in scenarios if item["scenario"] == scenario)
    scenario_vehicles = vehicles[vehicles["scenario"] == scenario]
    scenario_shelters = sorted(shelter_needs[shelter_needs["scenario"] == scenario]["shelter_id"].unique())

    default_shelter_index = scenario_shelters.index(scenario_meta["default_shelter"]) if scenario_meta["default_shelter"] in scenario_shelters else 0
    default_vehicle_values = list(scenario_vehicles["vehicle_id"])
    default_vehicle_index = default_vehicle_values.index(scenario_meta["default_vehicle"]) if scenario_meta["default_vehicle"] in default_vehicle_values else 0

    destination = st.sidebar.selectbox("Select destination shelter", scenario_shelters, index=default_shelter_index)
    vehicle_id = st.sidebar.selectbox("Select vehicle", default_vehicle_values, index=default_vehicle_index)
    closures_enabled = st.sidebar.toggle("Apply road closures", value=True)
    hazards_enabled = st.sidebar.toggle("Apply hazard warnings", value=True)
    confidence_threshold = st.sidebar.slider("Safety confidence threshold", 0.3, 0.95, 0.7, 0.05)

    st.header("Scenario Overview")
    st.write(scenario_meta["summary"])
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Available Vehicles")
        st.dataframe(scenario_vehicles, hide_index=True, use_container_width=True)
    with col2:
        st.subheader("Shelters and Needs")
        st.dataframe(shelter_needs[shelter_needs["scenario"] == scenario], hide_index=True, use_container_width=True)

    st.header("Incoming Emergency Reports")
    report_rows = raw_reports[scenario]
    st.dataframe(pd.DataFrame(report_rows), hide_index=True, use_container_width=True)
    if st.button("Run Signal Ingest Agent"):
        st.session_state.extracted_reports = orchestrator.run_signal_ingest(scenario)
    if "extracted_reports" in st.session_state:
        st.dataframe(
            pd.DataFrame([report.model_dump() for report in st.session_state.extracted_reports]),
            hide_index=True,
            use_container_width=True,
        )

    show_mcp_log(orchestrator.mcp_tool_calls)

    st.header("Route Planning")
    if st.button("Run Terrain Router Agent"):
        st.session_state.route = orchestrator.run_route_planning(
            scenario,
            destination,
            vehicle_id,
            closures_enabled=closures_enabled,
            hazards_enabled=hazards_enabled,
        )
    if "route" in st.session_state:
        route = st.session_state.route
        st.write("Candidate route:", " -> ".join(route.path) if route.path else "No verified safe route available.")
        st.metric("Total distance / cost", route.total_distance)
        st.write("Blocked roads avoided:", route.avoided_roads or "None")
        st.write("Risk flags:", route.risk_flags or "None")
        st.progress(route.confidence, text=f"Route confidence: {route.confidence:.0%}")
        st.caption(route.explanation)

    st.header("Supply Manifest")
    if st.button("Run Manifest Agent"):
        st.session_state.manifest = orchestrator.run_manifest(scenario, destination, vehicle_id)
    if "manifest" in st.session_state:
        manifest = st.session_state.manifest
        st.dataframe(
            pd.DataFrame([item.model_dump() for item in manifest.selected_items]),
            hide_index=True,
            use_container_width=True,
        )
        st.metric("Total weight kg", manifest.total_weight_kg)
        st.metric("Remaining capacity kg", manifest.remaining_capacity_kg)
        if manifest.unmet_requests:
            st.warning("Unmet requests remain because of vehicle capacity or missing supply definitions.")
            st.dataframe(pd.DataFrame(manifest.unmet_requests), hide_index=True, use_container_width=True)
        st.caption(manifest.explanation)

    st.header("Safety Review")
    if st.button("Run Full Workflow"):
        recommendation = orchestrator.run_full_workflow(
            scenario=scenario,
            destination_shelter=destination,
            vehicle_id=vehicle_id,
            confidence_threshold=confidence_threshold,
            closures_enabled=closures_enabled,
            hazards_enabled=hazards_enabled,
        )
        st.session_state.recommendation = recommendation
        st.session_state.recommendations.append(recommendation)
        st.session_state.extracted_reports = recommendation.extracted_reports
        st.session_state.route = recommendation.route
        st.session_state.manifest = recommendation.manifest

    if st.button("Run Safety Review Agent"):
        if all(key in st.session_state for key in ["route", "manifest", "extracted_reports"]):
            vehicle = orchestrator.mcp_client.get_vehicle_status(vehicle_id, scenario)
            st.session_state.safety_review = orchestrator.run_safety_review(
                st.session_state.route,
                st.session_state.manifest,
                st.session_state.extracted_reports,
                vehicle["max_payload_kg"],
                confidence_threshold,
            )
        else:
            st.error("Run signal ingest, route planning, and manifest generation first.")

    safety_review = None
    if "recommendation" in st.session_state:
        safety_review = st.session_state.recommendation.safety_review
    elif "safety_review" in st.session_state:
        safety_review = st.session_state.safety_review

    if safety_review is not None:
        if safety_review.safety_status == "FAIL":
            st.error(f"Safety status: {safety_review.safety_status}")
        elif safety_review.safety_status == "REVIEW_REQUIRED":
            st.warning(f"Safety status: {safety_review.safety_status}")
        else:
            st.success(f"Safety status: {safety_review.safety_status}")
        st.write("Reasons:", safety_review.reasons or "None")
        st.write("Warnings:", safety_review.warnings or "None")
        st.info("Human approval is always required before any simulated recommendation is finalized.")

    st.header("Human Approval Gate")
    reviewer_notes = st.text_area("Reviewer notes")
    active_recommendation = st.session_state.get("recommendation")
    approve_col, reject_col = st.columns(2)
    with approve_col:
        if st.button("Approve Recommendation", disabled=active_recommendation is None):
            active_recommendation.approval_status = "APPROVED_IN_SIMULATION"
            active_recommendation.simulated_decision = "approved"
            st.session_state.approval_log.append(
                build_approval_record(
                    active_recommendation,
                    "APPROVED_IN_SIMULATION",
                    "approved",
                    reviewer_notes,
                )
            )
            st.success("Recommendation approved in simulation only. No real dispatch has occurred.")
    with reject_col:
        if st.button("Reject / Request Alternate", disabled=active_recommendation is None):
            active_recommendation.approval_status = "REJECTED_IN_SIMULATION"
            active_recommendation.simulated_decision = "rejected"
            st.session_state.approval_log.append(
                build_approval_record(
                    active_recommendation,
                    "REJECTED_IN_SIMULATION",
                    "rejected",
                    reviewer_notes,
                )
            )
            st.warning("Recommendation rejected in simulation. No real dispatch has occurred.")

    if st.session_state.approval_log:
        st.subheader("Approval Log")
        st.dataframe(
            pd.DataFrame([record.model_dump() for record in st.session_state.approval_log]),
            hide_index=True,
            use_container_width=True,
        )

    st.header("Evaluation Dashboard")
    metrics = compute_metrics(st.session_state.recommendations)
    metric_cols = st.columns(5)
    metric_cols[0].metric("Blocked-road violations", metrics["blocked_road_violation_count"])
    metric_cols[1].metric("Overweight manifests", metrics["manifest_overweight_violations"])
    metric_cols[2].metric("Human review cases", f"{metrics['human_review_percentage']}%")
    metric_cols[3].metric("Route safety pass rate", f"{metrics['route_safety_pass_rate']}%")
    metric_cols[4].metric("Manifest validity", f"{metrics['manifest_validity_rate']}%")
    st.caption(
        "These metrics matter because the prototype should fail safe, avoid known blocked roads, respect vehicle capacity, "
        "and make uncertainty visible to a human reviewer."
    )


if __name__ == "__main__":
    main()
