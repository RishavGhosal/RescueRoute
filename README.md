# RescueRoute: Adaptive Crisis Logistics & Supply Dispatcher

RescueRoute is designed as a human-in-the-loop decision-support prototype, not as an autonomous emergency response platform.

This is a simulated decision-support prototype for educational purposes only. It is not intended for real emergency response, real routing, or real dispatch decisions.

## Problem Statement

Disaster coordinators often receive incomplete reports about damaged roads, shelter needs, and vehicle capacity. RescueRoute demonstrates how a multi-agent-style workflow can turn messy scenario text into structured recommendations while keeping every final decision under human review.

The prototype helps answer:

- Which roads are blocked or unsafe?
- Which shelters need supplies?
- Which supplies fit within a vehicle payload limit?
- Which routes avoid known blocked roads?
- Which recommendations require human review?

## How The Multi-Agent System Works

The Streamlit app calls `RescueRouteOrchestrator`, which coordinates four focused agents:

- `SignalIngestAgent` parses messy reports into structured Pydantic records.
- `TerrainRouterAgent` uses NetworkX to find routes that avoid impassable roads and flag uncertainty.
- `ManifestAgent` builds a weight-valid supply manifest using simple priority ordering.
- `SafetyReviewAgent` checks route safety, vehicle capacity, confidence thresholds, and human-review requirements.

The system never claims to dispatch supplies. It records only simulation fields such as `approval_status` and `simulated_decision`.

## Local Agent Skills

RescueRoute includes a lightweight local skill configuration at `config/agent_skills.json`. The app loads this config at runtime through `src/agent_skills.py`, and each agent uses its own section:

- `signal_ingest` controls known locations, incident keywords, supply aliases, request items, and uncertainty terms.
- `terrain_router` controls blocked-road statuses, hazard-review statuses, and route confidence scoring.
- `manifest` controls priority-based manifest ordering and unmet-request reasons.
- `safety_review` controls safety-fail terms, uncertainty escalation terms, and mandatory human approval.

The Streamlit UI displays these skills so the capstone demonstrates both agent specialization and multi-agent orchestration. The skills are local JSON config only; they do not require Ruflo, hidden MCP runtimes, external APIs, or private keys.

## Local MCP-Style Tool Layer

The app uses a local MCP-style mock tool layer to expose disaster scenario data, road closures, hazards, shelter needs, and vehicle status through structured tool calls. This demonstrates MCP-style tool access without relying on real emergency systems or external APIs.

Runtime data flow:

```text
Streamlit UI
  -> RescueRouteOrchestrator
    -> MCPClient
      -> local mock MCP server functions
        -> local JSON/CSV data files
    -> SignalIngestAgent
    -> TerrainRouterAgent
    -> ManifestAgent
    -> SafetyReviewAgent
  -> Human approval gate
```

During development, Codex used the available Ruflo MCP server for build-time orchestration checks and workflow guidance. The final app does not depend on Ruflo, Codex local NPX cache paths, hidden MCP runtimes, external APIs, or private keys.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run The App

```powershell
streamlit run app.py
```

Use the sidebar to choose a scenario, shelter, vehicle, road-closure toggle, hazard toggle, and safety confidence threshold. Run the full workflow for the cleanest demo path.

## Run Tests

```powershell
python -m pytest
```

The tests prove:

- Local agent skills load and drive agent behavior.
- MCP client retrieves local mock data.
- Orchestrator calls the MCP client before agents run.
- Routes avoid roads marked `impassable`.
- No verified route is returned when all roads are blocked.
- Uncertain routes require review.
- Manifests never exceed vehicle capacity.
- Low-confidence data triggers review.
- Human approval is always required.

## Generate Capstone Evidence Bundle

Use this command to rerun every local mock scenario, capture aggregate evaluation metrics and scenario-level safety outcomes, and save a submission-ready artifact:

```powershell
python -m src.evidence_bundle --format json --output artifacts/rescueroute_evidence_bundle.json
```

CSV output is also available:

```powershell
python -m src.evidence_bundle --format csv --output artifacts/rescueroute_evidence_bundle.csv
```

The Streamlit app also includes a **Generate Evidence Bundle** action under the Evaluation Dashboard. The generated bundle uses only local mock data, calls the orchestrator workflow, keeps `approval_status` and `simulated_decision` as simulation-only fields, and records `real_world_action_taken=false`.

## Demo Scenario Walkthrough

1. Select `Flood Scenario`, `Northview Shelter`, and `Truck A`.
2. Review messy incoming reports.
3. Run the full workflow.
4. Inspect the MCP Tool Call Log to see local tool access.
5. Review the candidate route, avoided roads, risk flags, and supply manifest.
6. Inspect the safety review.
7. Enter reviewer notes and approve or reject the recommendation in simulation only.
8. Review the evaluation dashboard.

## Safety And Limitations

RescueRoute is intentionally limited:

- Uses only local mock data.
- Does not connect to real emergency, dispatch, map, logistics, or public-safety APIs.
- Does not perform real routing.
- Does not auto-approve recommendations.
- Does not hide uncertainty.
- Requires human approval for every simulated recommendation.
- Fails safe when no verified safe route is available.

## Evaluation Metrics

The dashboard tracks:

- Blocked-road violation count.
- Manifest overweight violations.
- Percentage of cases requiring human review.
- Route safety pass rate.
- Manifest validity rate.

These metrics show whether the prototype respects safety constraints, vehicle capacity, uncertainty handling, and human-in-the-loop review.

## Future Improvements

- Add richer scenario data and more shelters.
- Add a simple graph visualization with Folium, PyVis, or another lightweight option.
- Add alternate route ranking instead of only shortest-path selection.
- Add scenario import/export for Kaggle notebook demonstrations.
- Add stronger natural-language parsing while preserving the same safety gate.
