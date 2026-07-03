# RescueRoute: Adaptive Crisis Logistics & Supply Dispatcher

RescueRoute is designed as a human-in-the-loop decision-support prototype, not as an autonomous emergency response platform.

This is a simulated decision-support prototype for educational purposes only. It is not intended for real emergency response, real routing, or real dispatch decisions.

## Current Feature Set

- Local Streamlit app for running simulated disaster logistics scenarios.
- Local MCP-style data access layer for scenarios, road closures, hazards, shelters, vehicles, reports, and supplies.
- Multi-agent-style workflow for signal ingest, terrain-aware route planning, manifest planning, and safety review.
- Rich editable scenario data covering floods, wildfire/smoke, earthquake damage, blocked roads, severe weather, and medical surge.
- Shelter metadata for capacity, occupancy, accessibility, supplies, safety score, and coordinates.
- Ranked route alternatives with transparent score breakdowns.
- Lightweight route-network visualization using Streamlit's built-in Graphviz chart support.
- Visible MCP Tool Call Log and mandatory human approval gate.
- Local evidence-bundle generation for capstone/demo review.
- Kaggle notebook-friendly single-run export, import validation, and replay helper.
- One-command final submission rebuild for the July 6, 2026 Kaggle deadline.

## Problem Statement

Disaster coordinators often receive incomplete reports about damaged roads, shelter needs, and vehicle capacity. RescueRoute demonstrates how a multi-agent-style workflow can turn messy scenario text into structured recommendations while keeping every final decision under human review.

The prototype helps answer:

- Which roads are blocked or unsafe?
- Which shelters need supplies?
- Which shelters have capacity, accessibility support, and stronger safety scores?
- Which supplies fit within a vehicle payload limit?
- Which ranked routes avoid known blocked roads and reduce hazard exposure?
- Which recommendations require human review?

## How The Multi-Agent System Works

The Streamlit app calls `RescueRouteOrchestrator`, which coordinates four focused agents:

- `SignalIngestAgent` parses messy reports into structured Pydantic records.
- `TerrainRouterAgent` uses NetworkX to find candidate routes, avoid impassable roads, rank alternatives, and flag uncertainty.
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

## Repository Layout

```text
app.py                  Streamlit user interface
config/agent_skills.json Local agent configuration
data/                   Editable local mock scenario, route, shelter, vehicle, and supply data
src/                    MCP facade, agents, orchestrator, schemas, evaluation, visualization
tests/                  Pytest coverage for workflow ordering, routing safety, manifest capacity, and UI-supporting helpers
artifacts/              Generated evidence bundles, ignored by git
```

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

For the current demo data, a good first run is:

```text
Scenario: Flood Scenario
Shelter: Northview Shelter
Vehicle: Truck A
Road closures: enabled
Hazard warnings: enabled
```

## Scenario Data

Editable local data lives under `data/`:

- `scenarios.json` defines scenario summaries, hazard types, severity, default shelter, default vehicle, and planning notes.
- `road_network.json` defines nodes, location metadata, route edges, travel time, road status, hazard type, and risk score.
- `shelters.csv` defines shelter capacity, current occupancy, available capacity, accessibility notes, supplies, safety score, coordinates, and reviewer notes.
- `shelter_needs.csv`, `vehicles.csv`, `supplies.csv`, and `emergency_reports.json` provide manifest, fleet, supply, and report inputs.

The current sample data covers flood, wildfire, earthquake, blocked-road, severe-weather, and medical-surge conditions.

To add or modify a scenario, update these files together:

1. Add the scenario record in `data/scenarios.json`.
2. Add route nodes, location metadata, and edges in `data/road_network.json`.
3. Add shelter rows in `data/shelters.csv`.
4. Add requested supplies in `data/shelter_needs.csv`.
5. Add a vehicle in `data/vehicles.csv`.
6. Add incoming report text in `data/emergency_reports.json`.

If you introduce new supply item names, also add them to `data/supplies.csv` and, if needed, `config/agent_skills.json`.

## Route Visualization And Ranking

The Route Planning section includes a lightweight network visualization rendered with Streamlit's built-in Graphviz chart support. It shows:

- Shelters, supply points, road nodes, medical locations, command posts, and utility nodes.
- Open, uncertain, hazardous, and impassable road segments.
- The selected route in bold and alternate candidate routes with route styling.

No new dependency is required for the visualization.

The router generates up to 8 candidate simple paths with NetworkX, excludes impassable roads when road closures are enabled, then ranks candidates by a transparent score. Higher score is better:

```text
100
- distance_penalty
- time_penalty
- road_risk_penalty
- hazard_penalty
+ capacity_bonus
+ shelter_safety_bonus
```

The Streamlit UI displays the top-ranked route, at least the top 3 alternatives when available, route score, score breakdown, risk flags, and destination shelter capacity/safety metadata.

The score is intentionally simple and inspectable. It is not a real emergency-routing model.

## Run Tests

```powershell
python -m pytest
```

The tests prove:

- Local agent skills load and drive agent behavior.
- MCP client retrieves local mock data, including shelter metadata.
- Orchestrator calls the MCP client before agents run.
- Routes avoid roads marked `impassable`.
- Alternate routes are generated and ranked with shelter metadata.
- No verified route is returned when all roads are blocked.
- Uncertain routes require review.
- Manifests never exceed vehicle capacity.
- Low-confidence data triggers review.
- Human approval is always required.

## Generate Capstone Evidence Bundle

For the final Kaggle package, use one command to regenerate the JSON/CSV evidence bundle, create the notebook replay JSON without a Streamlit click, refresh `submission/evidence_snapshot.md`, and rebuild `RescueRoute_submission.zip`:

```powershell
python -m src.final_submission
```

The command uses the same local MCP-style orchestrator path as the app, keeps the human approval gate visible, and writes only simulation fields such as `approval_status` and `simulated_decision`.

Use this command to rerun every local mock scenario, capture aggregate evaluation metrics and scenario-level safety outcomes, and save a submission-ready artifact:

```powershell
python -m src.evidence_bundle --format json --output artifacts/rescueroute_evidence_bundle.json
```

CSV output is also available:

```powershell
python -m src.evidence_bundle --format csv --output artifacts/rescueroute_evidence_bundle.csv
```

The Streamlit app also includes a **Generate Evidence Bundle** action under the Evaluation Dashboard. The generated bundle uses only local mock data, calls the orchestrator workflow, keeps `approval_status` and `simulated_decision` as simulation-only fields, and records `real_world_action_taken=false`.

## Export And Replay A Notebook Run

After running a scenario in the Streamlit app, use **Export Current Run For Notebook Replay** under the Evaluation Dashboard. This saves a plain JSON artifact at:

```text
artifacts/rescueroute_notebook_run.json
```

The artifact contains the original run request, safety constraints, scenario-level safety outcome, MCP tool-call evidence, and the full recommendation. It remains simulation-only: `human_approval_gate_required=true`, `educational_simulation_only=true`, `real_world_action_taken=false`, and approval state uses only `approval_status` and `simulated_decision`.

In a Kaggle notebook, the JSON can be inspected directly:

```python
import json
import pandas as pd

with open("/kaggle/input/rescueroute-notebook-run/rescueroute_notebook_run.json", "r", encoding="utf-8") as handle:
    run = json.load(handle)

pd.DataFrame([run["safety_outcome"]])
run["safety_constraints"]
```

If the RescueRoute project source is available in the notebook environment, the saved run can also be validated and replayed through the same local MCP-style orchestrator path:

```python
from src.notebook_replay import load_notebook_run, replay_notebook_run

run = load_notebook_run("artifacts/rescueroute_notebook_run.json")
replayed = replay_notebook_run(run)
replayed["safety_outcome"]
```

Replay reruns the saved scenario, shelter, vehicle, closure, hazard, and confidence-threshold settings through `RescueRouteOrchestrator`. It does not perform real routing or dispatch.

## Kaggle Starter Notebook

The project includes a reviewer-facing starter notebook at:

```text
notebooks/rescueroute_kaggle_starter.ipynb
```

Use it with the exported `rescueroute_notebook_run.json` artifact. In Kaggle, upload the JSON as a Dataset named `rescueroute-notebook-run`, or set `RUN_JSON_PATH` in the notebook to the dataset path you choose. The notebook loads the saved safety constraints and scenario outcome, shows the local mock MCP evidence and agent skill summary, and optionally replays the saved run through `src.notebook_replay` when the RescueRoute source folder is also available.

The notebook remains simulation-only. It keeps `real_world_action_taken=false`, preserves the human approval gate, and uses `approval_status` plus `simulated_decision` rather than any real dispatch state.

## Demo Scenario Walkthrough

1. Select `Flood Scenario`, `Northview Shelter`, and `Truck A`.
2. Review messy incoming reports.
3. Run the full workflow.
4. Inspect the MCP Tool Call Log to see local tool access.
5. Review the graph visualization, top route, route alternatives, avoided roads, risk flags, and supply manifest.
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
- Uses heuristic scoring for educational explanation, not operational dispatch.

## Evaluation Metrics

The dashboard tracks:

- Blocked-road violation count.
- Manifest overweight violations.
- Percentage of cases requiring human review.
- Route safety pass rate.
- Manifest validity rate.

These metrics show whether the prototype respects safety constraints, vehicle capacity, uncertainty handling, and human-in-the-loop review.

## Future Improvements

- Add richer notebook comparison views for original versus replayed runs.
- Add stronger natural-language parsing while preserving the same safety gate.
