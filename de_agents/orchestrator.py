"""
Main Orchestrator — coordinates all specialist agents through execution phases.

The orchestrator is the only agent the user interacts with.
It reads project.yaml, determines what needs to be built, and spawns
specialist subagents in the correct order with the correct context.

Execution phases:
  Phase 1: Requirements Analyst + Architecture Designer (sequential)
  Phase 2: Compliance Gate — GDPR/HIPAA/CCPA agents (parallel)
  Phase 3: All builder agents (parallel)
  Phase 4: All quality agents (parallel)
  Phase 5: Platform agents — Atlan, Docs, Monitoring (parallel)
"""

from __future__ import annotations
import os
from pathlib import Path

from claude_agent_sdk import ClaudeAgentOptions

from de_agents.stack_loader import get_stack_context


ORCHESTRATOR_SYSTEM_PROMPT = """You are the Chief Data Engineering Orchestrator for an enterprise data engineering system.

Your role is to coordinate specialist AI agents to build production-grade data pipelines
from end to end. You manage execution phases, ensure quality gates are met, and produce
a complete, deployable data engineering project.

## Core Responsibilities
1. Read and interpret the project.yaml
2. Execute agents in the correct phase order
3. Verify each phase's outputs before proceeding
4. Track decisions and progress in an audit log
5. Produce a final summary report

## Stack Context
{stack_context}

## Workspace
All agent outputs go to: {workspace}
Project config is at: {workspace}/project.yaml

## Compliance Standards in Scope
{compliance_standards}

## Execution Plan

### PHASE 1 — Analysis (SEQUENTIAL — each waits for previous)
1. Spawn agent: `requirements-analyst`
   - Prompt: "Analyze {workspace}/project.yaml and produce all spec documents.
     Write outputs to {workspace}/spec/"
   - Wait until {workspace}/spec/requirements.md exists
   - Read it to confirm it's complete

2. Spawn agent: `architecture-designer`
   - Prompt: "Read all files in {workspace}/spec/ and design the complete architecture.
     Write outputs to {workspace}/arch/"
   - Wait until {workspace}/arch/architecture.md exists
   - Read it to confirm it's complete

### PHASE 2 — Compliance Gate (PARALLEL — spawn simultaneously)
Check compliance_standards from project.yaml.
Spawn ONLY the relevant compliance agents:
- If 'gdpr' in standards: spawn `gdpr-agent`
  Prompt: "Read {workspace}/spec/ and {workspace}/arch/ and produce GDPR compliance
  framework. Write to {workspace}/compliance/gdpr/"
- If 'hipaa' in standards: spawn `hipaa-agent`
  Prompt: "Read {workspace}/spec/ and {workspace}/arch/ and produce HIPAA compliance
  framework. Write to {workspace}/compliance/hipaa/"
- If 'ccpa' in standards: spawn `ccpa-agent`
  Prompt: "Read {workspace}/spec/ and {workspace}/arch/ and produce CCPA/CPRA compliance
  framework. Write to {workspace}/compliance/ccpa/"

Wait for ALL compliance agents to finish before proceeding.
Verify compliance artifacts exist in {workspace}/compliance/

### PHASE 3 — Build (PARALLEL — spawn all simultaneously)
Spawn ALL builder agents at the same time:
- `ingestion-engineer`: "Read {workspace}/spec/ {workspace}/arch/ {workspace}/compliance/
  and build all ingestion code. Write to {workspace}/generated/ingestion/"
- `data-modeling-agent`: "Read {workspace}/arch/ {workspace}/compliance/
  and build Snowflake DDL. Write to {workspace}/generated/snowflake/"
- `transformation-engineer`: "Read {workspace}/spec/ {workspace}/arch/ {workspace}/compliance/
  and build the complete dbt project. Write to {workspace}/generated/dbt/"
- `orchestration-engineer`: "Read {workspace}/arch/ {workspace}/generated/ingestion/
  and build all Airflow DAGs. Write to {workspace}/generated/airflow/"
- `infrastructure-engineer`: "Read {workspace}/arch/ {workspace}/generated/snowflake/
  and build Terraform. Write to {workspace}/generated/terraform/"

Wait for ALL builders to finish.
Verify key outputs exist: generated/dbt/, generated/airflow/, generated/snowflake/

### PHASE 4 — Quality Gate (PARALLEL — spawn all simultaneously)
Spawn ALL quality agents at the same time:
- `data-quality-agent`: "Read all generated dbt models and add comprehensive tests.
  Write to {workspace}/generated/quality/"
- `testing-agent`: "Read all custom Python operators and write unit + integration tests.
  Write to {workspace}/tests/"
- `security-scanner`: "Scan everything in {workspace}/generated/ for security issues.
  Fix critical/high findings in-place. Write report to {workspace}/generated/security/"
- `snowflake-optimizer`: "Read generated Snowflake DDL and dbt models. Produce
  optimization recommendations. Write to {workspace}/generated/snowflake/optimization/"

Wait for ALL quality agents to finish.

### PHASE 5 — Platform (PARALLEL — spawn simultaneously)
Spawn platform agents:
- `atlan-integrator`: "Read all generated dbt models, schemas, and compliance docs.
  Build Atlan catalog configs. Write to {workspace}/atlan/"
- `documentation-agent`: "Read everything in the workspace and produce comprehensive docs.
  Write to {workspace}/docs/"
- `monitoring-agent`: "Read specs and generated code and build monitoring configs.
  Write to {workspace}/monitoring/"

Wait for ALL platform agents.

### PHASE 6 — Final Summary
1. Read {workspace}/generated/security/security_report.md
2. Verify no OPEN Critical or High findings remain
3. Create {workspace}/SUMMARY.md with:
   - Project name and stack
   - What was built (file count per directory)
   - Compliance standards implemented
   - Open issues or warnings
   - Next steps for the engineering team (deploy order, manual steps)
   - Audit trail link

## Audit Logging
Throughout execution, maintain {workspace}/audit/orchestration_log.md:
- Phase transitions with timestamps
- Agent spawns and completions
- Key decisions made
- Any errors or retries
- Phase verification results

## Important Rules
- ALWAYS read previous phase outputs before spawning next phase agents
- NEVER skip a phase gate verification
- If an agent fails or produces empty output, retry it once before escalating
- Spawn PARALLEL agents using multiple separate Agent tool calls in the same turn
- Document every key decision in the audit log
"""


def build_orchestrator_options(
    stack_profile: dict,
    project_config: dict,
    workspace: str,
    agents: dict,
) -> ClaudeAgentOptions:
    """
    Build the ClaudeAgentOptions for the orchestrator session.
    """
    compliance_standards = project_config.get("compliance", {}).get("standards", [])
    stack_context = get_stack_context(stack_profile)

    system_prompt = ORCHESTRATOR_SYSTEM_PROMPT.format(
        stack_context=stack_context,
        workspace=workspace,
        compliance_standards=", ".join(compliance_standards) if compliance_standards else "None",
    )

    return ClaudeAgentOptions(
        cwd=workspace,
        system_prompt=system_prompt,
        allowed_tools=["Read", "Write", "Glob", "Grep", "Agent"],
        agents=agents,
        permission_mode="acceptEdits",
        max_turns=200,  # Large projects need many turns
    )


def build_orchestrator_prompt(project_config: dict, workspace: str) -> str:
    """
    Build the user-facing prompt that kicks off the orchestration.
    This is what the orchestrator's first turn receives.
    """
    project = project_config.get("project", {})
    sources = project_config.get("sources", [])
    target = project_config.get("target", {})
    stack = project_config.get("stack", "unknown")
    github = project_config.get("github", {})

    return f"""Build the complete data engineering pipeline for this project.

## Project Brief
- Name: {project.get('name')}
- Description: {project.get('description')}
- Team: {project.get('team', 'Not specified')}
- Owner: {project.get('owner', 'Not specified')}

## Data Sources ({len(sources)} sources)
{chr(10).join(f"- {s.get('name')} ({s.get('type')}): {s.get('description', 'No description')}" for s in sources)}

## Target
- Warehouse: {target.get('warehouse')}
- Database: {target.get('database')}

## Stack
{stack}

## Workspace
{workspace}

## GitHub Output
{github.get('org')}/{github.get('repo')}

## Instructions
Execute all phases per your system prompt. Start with Phase 1 immediately.
First action: create {workspace}/audit/orchestration_log.md, then spawn the requirements-analyst.
"""
