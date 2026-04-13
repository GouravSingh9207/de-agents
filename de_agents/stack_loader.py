"""
Loads and validates stack profiles from YAML files.
Stack profiles define tool-specific templates, patterns, and instructions
for each layer of the data engineering stack.

This is the key mechanism for making agents stack-agnostic.
Each project specifies a stack name → we load the matching profile →
agents inject profile details into their prompts.
"""

from __future__ import annotations
import os
import yaml
from pathlib import Path
from typing import Any


PROFILES_DIR = Path(__file__).parent.parent / "stack_profiles"


def load_stack_profile(stack_name: str) -> dict[str, Any]:
    """
    Load a stack profile YAML by name.
    Raises FileNotFoundError if the profile doesn't exist.
    """
    profile_path = PROFILES_DIR / f"{stack_name}.yaml"
    if not profile_path.exists():
        available = [f.stem for f in PROFILES_DIR.glob("*.yaml")]
        raise FileNotFoundError(
            f"Stack profile '{stack_name}' not found. "
            f"Available profiles: {available}"
        )

    with open(profile_path) as f:
        return yaml.safe_load(f)


def list_available_stacks() -> list[str]:
    """Return all available stack profile names."""
    return [f.stem for f in PROFILES_DIR.glob("*.yaml")]


def get_stack_context(profile: dict[str, Any]) -> str:
    """
    Build a concise context string from a stack profile,
    injected into each agent's system prompt.
    """
    lines = [
        f"Orchestrator: {profile.get('orchestrator', 'N/A')}",
        f"Transformer: {profile.get('transformer', 'N/A')}",
        f"Warehouse: {profile.get('warehouse', 'N/A')}",
        f"Catalog: {profile.get('catalog', 'N/A')}",
        f"IaC: {profile.get('iac', 'N/A')}",
        f"Quality tools: {', '.join(profile.get('quality', []))}",
        f"Ingestion methods: {', '.join(profile.get('ingestion', []))}",
        f"Monitoring: {', '.join(profile.get('monitoring', []))}",
    ]

    patterns = profile.get("patterns", {})
    if patterns:
        lines.append("\nConventions & Patterns:")
        for key, value in patterns.items():
            lines.append(f"  {key}: {value}")

    return "\n".join(lines)
