# RescueRoute Kaggle Capstone Artifact

## Project Title

RescueRoute: Human-Gated Crisis Logistics Decision Support

## Short Description

RescueRoute is a local Streamlit prototype that demonstrates a multi-agent workflow for simulated disaster logistics. It ingests messy reports, ranks route options, builds vehicle-safe supply manifests, and runs a safety review before presenting a recommendation to a human reviewer. The system is intentionally simulation-only and never claims that supplies have been dispatched.

## Capstone Narrative

In disaster response, incomplete information can create unsafe decisions: roads may be blocked, shelter needs may change, vehicles may be overloaded, and low-confidence reports may hide critical uncertainty. RescueRoute explores how agents can help organize this complexity without replacing human judgment.

The project uses a local orchestrator, a local MCP-style data access layer, and four focused agents. The orchestrator retrieves scenario context before agent execution, then coordinates signal ingest, terrain-aware routing, capacity-bounded manifest planning, and safety review. The Streamlit interface keeps the important evidence visible: incoming reports, route alternatives, risk flags, vehicle capacity, unmet requests, MCP tool calls, safety reasons, and a required human approval gate.

## What The Prototype Demonstrates

- Agent specialization: each agent owns a narrow part of the workflow.
- Tool grounding: local scenario data flows through an MCP-style client/server layer.
- Constraint handling: routes are checked against blocked-road constraints and manifests are checked against vehicle capacity.
- Transparency: the UI shows route scoring, alternatives, risks, and local MCP tool calls.
- Human oversight: every recommendation requires simulated human approval or rejection.
- Evidence generation: a reproducible bundle reruns all mock scenarios and records metrics.
- Notebook reuse: a single-run JSON export can be loaded or replayed in a Kaggle notebook.

## Architecture Summary

```text
Streamlit app
  -> RescueRouteOrchestrator
    -> local MCP-style data tools
    -> SignalIngestAgent
    -> TerrainRouterAgent
    -> ManifestAgent
    -> SafetyReviewAgent
  -> Human Approval Gate
  -> Evidence Bundle / Notebook Replay Export
```

The final app runs as a normal local Python Streamlit project. It does not depend on external APIs, private keys, hidden MCP runtimes, Codex local NPX cache paths, or Ruflo processes.

## Evidence Summary

The June 28, 2026 local evidence bundle ran 4 mock scenarios through the full workflow:

| Metric | Result |
| --- | ---: |
| Blocked-road violations | 0 |
| Manifest overweight violations | 0 |
| Human review coverage | 100.0% |
| Route safety pass rate | 100.0% |
| Manifest validity rate | 100.0% |

Each scenario recorded 8 local MCP tool calls and remained in `REVIEW_REQUIRED` status for human oversight. The evidence bundle records `real_world_action_taken=false`.

## Demo Script

1. Start the app:

   ```powershell
   .\.venv\Scripts\streamlit.exe run app.py
   ```

2. Select `Flood Scenario`, `Northview Shelter`, and `Truck A`.
3. Confirm that road closures and hazard warnings are enabled.
4. Review the scenario summary, shelter metadata, and incoming reports.
5. Click `Run Full Workflow`.
6. Show the MCP Tool Call Log to demonstrate local tool-grounded context retrieval.
7. Show the route visualization, top route, alternatives, avoided roads, risk flags, and score breakdown.
8. Show the supply manifest and remaining vehicle capacity.
9. Show the safety review and the mandatory human approval gate.
10. Generate the evidence bundle from the Evaluation Dashboard.
11. Export the current run for Kaggle notebook replay if you want a single-run JSON artifact.

## Safety Statement For Submission

RescueRoute is a simulated decision-support prototype for educational use only. It is not a real emergency response platform and does not perform real dispatch, real routing, or real logistics operations. The prototype keeps uncertainty visible, validates local mock constraints, and requires a human reviewer before any simulated approval is recorded.

## Suggested Kaggle Submission Blurb

RescueRoute demonstrates a human-gated multi-agent workflow for simulated crisis logistics. A local MCP-style layer supplies scenario, road, shelter, vehicle, and supply data to an orchestrator, which then coordinates signal ingest, terrain routing, manifest planning, and safety review agents. The app keeps tool-call evidence, route risks, capacity constraints, uncertainty, and reviewer notes visible in Streamlit. A reproducible evidence bundle reruns all local mock scenarios and shows 0 blocked-road violations, 0 overweight manifests, 100.0% route safety pass rate, 100.0% manifest validity, and 100.0% human-review coverage. A single-run JSON export can also be loaded or replayed in a Kaggle notebook. The project is intentionally simulation-only: it does not connect to emergency systems, does not dispatch supplies, and records only human-reviewed simulated decisions.

