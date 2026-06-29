import json
from pathlib import Path


NOTEBOOK_PATH = Path("notebooks/rescueroute_kaggle_starter.ipynb")


def _joined_notebook_source() -> str:
    notebook = json.loads(NOTEBOOK_PATH.read_text(encoding="utf-8"))
    return "\n".join("".join(cell.get("source", [])) for cell in notebook["cells"])


def test_kaggle_starter_notebook_is_valid_json_and_uses_python_kernel():
    notebook = json.loads(NOTEBOOK_PATH.read_text(encoding="utf-8"))

    assert notebook["nbformat"] == 4
    assert notebook["metadata"]["kernelspec"]["name"] == "python3"
    assert any(cell["cell_type"] == "markdown" for cell in notebook["cells"])
    assert any(cell["cell_type"] == "code" for cell in notebook["cells"])


def test_kaggle_starter_notebook_preserves_replay_and_safety_framing():
    source = _joined_notebook_source()

    assert "rescueroute_notebook_run.json" in source
    assert "load_notebook_run" in source
    assert "replay_notebook_run" in source
    assert "educational_simulation_only" in source
    assert "human_approval_gate_required" in source
    assert "real_world_action_taken" in source
    assert "approval_status" in source
    assert "simulated_decision" in source
    assert '"dispatched": true' not in source.lower()
