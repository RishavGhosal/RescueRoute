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

Rebuild the complete final submission package from the current repo with:

```powershell
python -m src.final_submission
```

This regenerates:

- `artifacts/rescueroute_evidence_bundle.json`
- `artifacts/rescueroute_evidence_bundle.csv`
- `artifacts/rescueroute_notebook_run.json`
- `submission/evidence_snapshot.md`
- `RescueRoute_submission.zip`

The notebook replay artifact is created from the default local mock scenario without requiring a manual Streamlit click. The Streamlit app still includes **Export Current Run For Notebook Replay** when you want a scenario-specific replay artifact from an interactive run.

All artifact types are simulation-only. They record safety constraints, MCP-style tool-call evidence, and human-review fields; they do not record real-world dispatch.
