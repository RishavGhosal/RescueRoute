# RescueRoute Kaggle Agents for Good Submission Package

This folder packages RescueRoute for the Kaggle Agents for Good capstone due July 6, 2026.

RescueRoute is a simulated crisis-logistics decision-support prototype for educational use only. It is not a production emergency response, dispatch, routing, or public-safety system.

## Package Contents

- `project_summary.md` - concise submission summary and value proposition.
- `architecture_overview.md` - current app, agent, MCP-style data, and evidence flow.
- `safety_limitations.md` - explicit safety boundaries, human gate, and known limitations.
- `kaggle_capstone_artifact.md` - polished reusable capstone writeup with demo script and evidence.
- `evidence_snapshot.md` - compact snapshot from the generated evidence bundle.

## Reusable Artifacts

Fresh all-scenario evidence was generated on June 28, 2026 using:

```powershell
.\.venv\Scripts\python.exe -m src.evidence_bundle --format json --output artifacts\rescueroute_evidence_bundle.json
.\.venv\Scripts\python.exe -m src.evidence_bundle --format csv --output artifacts\rescueroute_evidence_bundle.csv
```

The Streamlit app also includes a Kaggle notebook-friendly single-run export. After running a scenario, use **Export Current Run For Notebook Replay** to save:

```text
artifacts/rescueroute_notebook_run.json
```

Both artifact types are simulation-only. They record safety constraints, MCP-style tool-call evidence, and human-review fields; they do not record real-world dispatch.

