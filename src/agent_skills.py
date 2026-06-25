from __future__ import annotations

import copy
import json
from functools import lru_cache
from pathlib import Path
from typing import Any


CONFIG_PATH = Path(__file__).resolve().parents[1] / "config" / "agent_skills.json"
REQUIRED_AGENTS = ("signal_ingest", "terrain_router", "manifest", "safety_review")


@lru_cache(maxsize=1)
def load_agent_skills(path: str | Path = CONFIG_PATH) -> dict[str, dict[str, Any]]:
    config_path = Path(path)
    with config_path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)

    missing = [agent for agent in REQUIRED_AGENTS if agent not in data]
    if missing:
        raise ValueError(f"Missing agent skill config for: {', '.join(missing)}")
    return data


class AgentSkillRegistry:
    """Read-only local skill registry used by agents at runtime."""

    def __init__(self, skills: dict[str, dict[str, Any]] | None = None) -> None:
        self._skills = copy.deepcopy(skills) if skills is not None else copy.deepcopy(load_agent_skills())

    def for_agent(self, agent_key: str) -> dict[str, Any]:
        if agent_key not in self._skills:
            raise KeyError(f"Unknown agent skill: {agent_key}")
        return copy.deepcopy(self._skills[agent_key])

    def summary(self) -> list[dict[str, Any]]:
        return [
            {
                "agent": agent_key,
                "skill_name": config.get("skill_name", agent_key),
                "demonstrates": list(config.get("demonstrates", [])),
            }
            for agent_key, config in self._skills.items()
        ]
