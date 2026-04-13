"""
All specialist subagent definitions.
Each module returns AgentDefinition objects parameterized by stack profile.
"""

from de_agents.agents.analysis import get_analysis_agents
from de_agents.agents.builders import get_builder_agents
from de_agents.agents.quality import get_quality_agents
from de_agents.agents.platform import get_platform_agents
from de_agents.agents.compliance import get_compliance_agents


def get_all_agents(stack_profile: dict, project_config: dict, workspace: str) -> dict:
    """
    Assemble the full agent registry for a given stack + project.
    Returns a flat dict[str, AgentDefinition] passed to ClaudeAgentOptions.
    """
    all_agents = {}
    all_agents.update(get_analysis_agents(stack_profile, project_config, workspace))
    all_agents.update(get_builder_agents(stack_profile, project_config, workspace))
    all_agents.update(get_quality_agents(stack_profile, project_config, workspace))
    all_agents.update(get_platform_agents(stack_profile, project_config, workspace))
    all_agents.update(get_compliance_agents(stack_profile, project_config, workspace))
    return all_agents
