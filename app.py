from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from src.evaluation import compute_metrics
from src.evidence_bundle import write_evidence_bundle
from src.graph_visualization import build_route_network_dot
from src.mcp_server import DATA_DIR
from src.notebook_replay import write_notebook_run_export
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
    shelters = pd.read_csv(DATA_DIR / "shelters.csv")
    shelter_needs = pd.read_csv(DATA_DIR / "shelter_needs.csv")
    reports = json.loads((DATA_DIR / "emergency_reports.json").read_text(encoding="utf-8"))
    road_network = json.loads((DATA_DIR / "road_network.json").read_text(encoding="utf-8"))
    return scenarios, vehicles, shelters, shelter_needs, reports, road_network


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


def show_agent_skills(orchestrator: RescueRouteOrchestrator) -> None:
    st.subheader("Agent Skills")
    st.caption("Loaded from local config at runtime. These settings drive the agents; they are not external services.")
    skill_rows = []
    for skill in orchestrator.get_agent_skill_summary():
        skill_rows.append(
            {
                "agent": skill["agent"],
                "skill": skill["skill_name"],
                "demonstrates": ", ".join(skill["demonstrates"]),
            }
        )
    st.dataframe(pd.DataFrame(skill_rows), hide_index=True, use_container_width=True)


def main() -> None:
    st.set_page_config(page_title="RescueRoute", layout="wide")
    scenarios, vehicles, shelters, shelter_needs, raw_reports, road_networks = load_static_data()
    orchestrator = get_orchestrator()

    if "recommendations" not in st.session_state:
        st.session_state.recommendations = []
    if "approval_log" not in st.session_state:
        st.session_state.approval_log = []

    st.title("RescueRoute: Crisis Logistics Decision-Support Agent")
    st.warning(DISCLAIMER)
    show_agent_skills(orchestrator)

    scenario_names = [scenario["scenario"] for scenario in scenarios]
    scenario = st.sidebar.selectbox("Select scenario", scenario_names)
    scenario_meta = next(item for item in scenarios if item["scenario"] == scenario)
    scenario_vehicles = vehicles[vehicles["scenario"] == scenario]
    scenario_shelter_rows = shelters[shelters["scenario"] == scenario]
    scenario_shelters = sorted(scenario_shelter_rows["shelter_id"].unique())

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
    st.caption(f"Hazard types: {', '.join(scenario_meta.get('hazard_types', []))}")
    st.info(scenario_meta.get("planning_notes", "Keep uncertainty visible for human review."))
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Available Vehicles")
        st.dataframe(scenario_vehicles, hide_index=True, use_container_width=True)
    with col2:
        st.subheader("Shelter Metadata")
        st.dataframe(scenario_shelter_rows, hide_index=True, use_container_width=True)

    st.subheader("Shelter Needs")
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
    active_route = st.session_state.get("route")
    active_route_path = active_route.path if active_route is not None else []
    active_alternates = active_route.alternate_routes if active_route is not None else []
    st.subheader("Route Network Visualization")
    st.caption("Green nodes are shelters, blue nodes are supply points, red nodes are medical locations, red edges are blocked, orange edges are hazardous or uncertain, and the selected route is bold.")
    st.graphviz_chart(
        build_route_network_dot(
            road_networks[scenario],
            selected_route=active_route_path,
            ranked_routes=active_alternates,
        ),
        use_container_width=True,
    )
    if "route" in st.session_state:
        route = st.session_state.route
        st.write("Top-ranked route:", " -> ".join(route.path) if route.path else "No verified safe route available.")
        st.metric("Total distance / cost", route.total_distance)
        st.metric("Estimated travel time minutes", route.total_time_min)
        st.metric("Route score", route.score)
        st.write("Blocked roads avoided:", route.avoided_roads or "None")
        st.write("Risk flags:", route.risk_flags or "None")
        if route.destination_metadata:
            st.write(
                "Destination shelter capacity:",
                f"{route.destination_metadata.get('available_capacity')} available of {route.destination_metadata.get('capacity')}",
            )
            st.write("Destination shelter safety score:", route.destination_metadata.get("safety_score"))
        if route.score_breakdown:
            st.write("Score breakdown")
            st.dataframe(pd.DataFrame([route.score_breakdown]), hide_index=True, use_container_width=True)
        if route.alternate_routes:
            st.subheader("Ranked Route Alternatives")
            alternate_rows = [
                {
                    "rank": alt.rank,
                    "route": " -> ".join(alt.path),
                    "distance": alt.total_distance,
                    "travel_time_min": alt.total_time_min,
                    "score": alt.score,
                    "risk_flags": "; ".join(alt.risk_flags) or "None",
                    "reason": alt.explanation,
                }
                for alt in route.alternate_routes[:3]
            ]
            st.dataframe(pd.DataFrame(alternate_rows), hide_index=True, use_container_width=True)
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
        if "recommendation" in st.session_state:
            with st.expander("Agent skills used in this recommendation"):
                st.dataframe(
                    pd.DataFrame(
                        [
                            {
                                "agent": skill["agent"],
                                "skill": skill["skill_name"],
                                "demonstrates": ", ".join(skill["demonstrates"]),
                            }
                            for skill in st.session_state.recommendation.agent_skill_summary
                        ]
                    ),
                    hide_index=True,
                    use_container_width=True,
                )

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

    st.subheader("Capstone Evidence Bundle")
    evidence_format = st.radio("Artifact format", ["json", "csv"], horizontal=True)
    if st.button("Generate Evidence Bundle"):
        output_path = Path("artifacts") / f"rescueroute_evidence_bundle.{evidence_format}"
        saved_path, bundle = write_evidence_bundle(
            output_path=output_path,
            output_format=evidence_format,
            confidence_threshold=confidence_threshold,
            closures_enabled=closures_enabled,
            hazards_enabled=hazards_enabled,
        )
        st.session_state.evidence_bundle_path = saved_path
        st.session_state.evidence_bundle = bundle
        st.success(f"Saved simulation evidence artifact to {saved_path}")

    if "evidence_bundle" in st.session_state:
        bundle = st.session_state.evidence_bundle
        saved_path = st.session_state.evidence_bundle_path
        st.dataframe(pd.DataFrame(bundle["safety_outcomes"]), hide_index=True, use_container_width=True)
        mime_type = "application/json" if saved_path.suffix == ".json" else "text/csv"
        st.download_button(
            "Download Evidence Bundle",
            data=saved_path.read_bytes(),
            file_name=saved_path.name,
            mime=mime_type,
        )
        st.caption(
            "The bundle reruns local mock scenarios through the orchestrator and records metrics, safety outcomes, "
            "MCP tool-call evidence, and simulation-only approval fields."
        )

    st.subheader("Kaggle Notebook Replay Export")
    st.caption(
        "Exports the current scenario run as plain JSON for notebook import or replay. "
        "The artifact keeps the human approval gate, safety constraints, MCP evidence, and simulation-only fields visible."
    )
    if st.button("Export Current Run For Notebook Replay", disabled=active_recommendation is None):
        output_path = Path("artifacts") / "rescueroute_notebook_run.json"
        saved_path, notebook_artifact = write_notebook_run_export(
            recommendation=active_recommendation,
            output_path=output_path,
            confidence_threshold=confidence_threshold,
            closures_enabled=closures_enabled,
            hazards_enabled=hazards_enabled,
        )
        st.session_state.notebook_replay_path = saved_path
        st.session_state.notebook_replay_artifact = notebook_artifact
        st.success(f"Saved notebook replay artifact to {saved_path}")

    if "notebook_replay_artifact" in st.session_state:
        notebook_artifact = st.session_state.notebook_replay_artifact
        saved_path = st.session_state.notebook_replay_path
        st.json(notebook_artifact["safety_constraints"], expanded=False)
        st.dataframe(pd.DataFrame([notebook_artifact["safety_outcome"]]), hide_index=True, use_container_width=True)
        st.download_button(
            "Download Notebook Replay JSON",
            data=saved_path.read_bytes(),
            file_name=saved_path.name,
            mime="application/json",
        )


if __name__ == "__main__":
    main()
