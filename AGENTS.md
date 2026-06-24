# RescueRoute Agent Instructions

RescueRoute is a simulated decision-support prototype for educational use only. Do not present it as a production emergency response platform.

## Development Guidance

- Use Ruflo MCP during build/development when available for orchestration guidance, planning, code analysis, and workflow validation.
- Do not require the final app to depend on Codex local NPX cache paths, Ruflo processes, hidden MCP runtimes, external APIs, or private keys.
- Keep the app runnable as a normal local Python Streamlit project.

## Safety Rules

- Keep safety constraints visible in the app and README.
- Do not remove the human approval gate.
- Do not claim production readiness.
- Do not claim that supplies have been dispatched.
- Do not add real emergency dispatch APIs.
- Use only simulation fields such as `approval_status` and `simulated_decision`.
- Do not introduce fields such as `dispatched=true`.

## Data And Workflow Rules

- Scenario data should flow through the local MCP-style client/server layer where appropriate.
- The Streamlit app should call the orchestrator for workflow execution.
- The orchestrator should retrieve scenario context through the MCP client before running agents.
- All routes must be validated against blocked-road constraints.
- All manifests must be validated against vehicle capacity.
- Unknown, uncertain, low-confidence, hazardous, or impassable conditions must remain visible to the reviewer.

## Test Expectations

- Run `python -m pytest` before considering changes complete.
- Keep tests for MCP client behavior, orchestrator ordering, routing safety, manifest capacity, signal ingest, and safety review.
- If Streamlit UI behavior changes, verify `streamlit run app.py` still launches successfully.
