# Architecture Overview

## Runtime Flow

```text
Streamlit UI
  -> RescueRouteOrchestrator
    -> MCPClient
      -> local mock MCP server functions
        -> data/*.json and data/*.csv
    -> SignalIngestAgent
    -> TerrainRouterAgent
    -> ManifestAgent
    -> SafetyReviewAgent
  -> Human Approval Gate
  -> Evidence Bundle / Notebook Replay Export
```

## Main Components

- `app.py` provides the Streamlit interface, visible disclaimer, agent skill display, route visualization, MCP tool-call log, safety review, approval gate, evidence generation action, and notebook replay export action.
- `src/orchestrator.py` coordinates the workflow and retrieves scenario context through `MCPClient` before running agents.
- `src/mcp_client.py` and `src/mcp_server.py` provide local MCP-style tool access for scenarios, reports, road networks, hazards, shelters, vehicles, needs, and supplies.
- `config/agent_skills.json` defines runtime-loaded local skills for each agent.
- `src/evidence_bundle.py` reruns all mock scenarios and writes JSON or CSV evidence artifacts.
- `src/notebook_replay.py` writes, validates, loads, and replays a single-run JSON artifact for Kaggle notebook review.
- `tests/` covers MCP client behavior, orchestrator ordering, routing safety, manifest capacity, signal ingest, safety review, graph helper behavior, agent skills, evidence bundle generation, and notebook replay validation.

## Agent Responsibilities

| Agent | Responsibility | Safety-Relevant Output |
| --- | --- | --- |
| Signal ingest | Parses local emergency report text | Confidence scores, uncertainty terms, extracted needs |
| Terrain router | Ranks route candidates | Avoided roads, risk flags, impassable-road checks |
| Manifest planner | Builds capacity-bounded supply manifest | Total weight, remaining capacity, unmet requests |
| Safety review | Checks route, manifest, confidence, and review rules | `PASS`, `REVIEW_REQUIRED`, or `FAIL` plus reasons |

## MCP-Style Grounding

The app does not let agents invent operational context. Scenario data flows through the local MCP-style layer where appropriate, and the Streamlit UI exposes the MCP tool-call log for review. The generated evidence bundle currently records 8 local MCP tool calls per scenario run.

## Evidence Generation

All-scenario evidence can be regenerated with:

```powershell
.\.venv\Scripts\python.exe -m src.evidence_bundle --format json --output artifacts\rescueroute_evidence_bundle.json
.\.venv\Scripts\python.exe -m src.evidence_bundle --format csv --output artifacts\rescueroute_evidence_bundle.csv
```

Single-run Kaggle notebook export is available from the Streamlit Evaluation Dashboard after running a scenario. It writes `artifacts/rescueroute_notebook_run.json`, validates simulation-only constraints, and can replay the same run request through `RescueRouteOrchestrator`.

