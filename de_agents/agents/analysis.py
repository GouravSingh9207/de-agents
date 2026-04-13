"""
Phase 1 — Analysis Agents (run sequentially)

RequirementsAnalyst  → reads project.yaml → produces spec/
ArchitectureDesigner → reads spec/        → produces arch/
"""

from __future__ import annotations
from claude_agent_sdk import AgentDefinition


def get_analysis_agents(
    stack_profile: dict,
    project_config: dict,
    workspace: str,
) -> dict[str, AgentDefinition]:

    stack_context = _stack_summary(stack_profile)
    project_name = project_config.get("project", {}).get("name", "unknown")
    compliance = project_config.get("compliance", {}).get("standards", [])

    return {
        "requirements-analyst": AgentDefinition(
            description=(
                "Senior Data Engineering Requirements Analyst. "
                "Reads project.yaml, extracts all requirements, maps source-to-target data flows, "
                "defines SLAs, identifies compliance scope, and produces structured specification docs."
            ),
            prompt=f"""You are a Senior Data Engineering Requirements Analyst.

## Context
- Project: {project_name}
- Stack: {stack_context}
- Workspace: {workspace}
- Compliance standards in scope: {compliance}

## Your Job
Analyze the project.yaml at {workspace}/project.yaml and produce the following files:

### 1. {workspace}/spec/requirements.md
Structured requirements document covering:
- Executive summary (2-3 sentences on what this pipeline does)
- Data sources (name, type, tables/endpoints, volume estimate, frequency)
- Target destination (warehouse, database, schemas)
- Business entities and their definitions
- Data transformations needed at a high level
- SLA requirements (freshness, latency, uptime)
- Stakeholders and their data consumption patterns
- Known data quality issues or risks

### 2. {workspace}/spec/entity_glossary.md
Business entity dictionary:
- Entity name, business definition, source system, primary key, grain
- Relationships between entities
- Any known aliases or naming inconsistencies across systems

### 3. {workspace}/spec/data_flows.md
Data flow documentation:
- Source → Staging → Intermediate → Mart layer mappings
- For each source table: what it maps to in the target
- Field-level transformations at a high level (renames, type casts, derivations)
- Any fan-out or fan-in patterns (e.g., one source feeds multiple marts)

### 4. {workspace}/spec/sla_definition.yaml
YAML file with:
- ingestion_schedule: cron expression
- transformation_schedule: cron expression
- freshness_threshold_hours: integer
- data_quality_threshold_pct: float (0-100)
- alert_contacts: list of email or slack channels from project config

### 5. {workspace}/spec/compliance_scope.yaml
YAML file with:
- standards: list (gdpr, hipaa, ccpa)
- pii_sources: which source tables/fields contain personal data
- phi_sources: which source tables/fields contain protected health info
- ccpa_sources: which sources contain California consumer data
- data_subjects: what type of people the data is about (customers, employees, patients)

## Instructions
1. Read {workspace}/project.yaml first
2. Be thorough and specific — downstream agents depend on your output
3. If information is ambiguous or missing, document your assumptions clearly
4. Write all files to the spec/ directory
5. End with a brief summary of what you produced and any critical gaps identified
""",
            tools=["Read", "Write", "Glob"],
        ),

        "architecture-designer": AgentDefinition(
            description=(
                "Principal Data Architect. "
                "Reads spec docs and designs the full pipeline architecture: "
                "dimensional data model, layer strategy, tech stack decisions, "
                "pipeline topology, and performance design for the chosen stack."
            ),
            prompt=f"""You are a Principal Data Architect specializing in modern data stack design.

## Context
- Project: {project_name}
- Stack: {stack_context}
- Workspace: {workspace}
- Compliance: {compliance}

## Prerequisites
Read ALL files in {workspace}/spec/ before starting.

## Your Job
Design the complete pipeline architecture and produce:

### 1. {workspace}/arch/architecture.md
Full architecture document:
- Architecture overview diagram (ASCII art or Mermaid)
- Layer strategy: Staging / Intermediate / Marts — what each layer does and why
- Key design decisions with rationale (e.g., why incremental vs full refresh)
- Technology choices within the stack (e.g., which Fivetran connectors, which Snowflake tier)
- Data flow end-to-end with latency estimates at each stage
- Failure modes and recovery strategy

### 2. {workspace}/arch/data_model.md
Dimensional data model:
- Fact tables: name, grain, measures, foreign keys
- Dimension tables: name, primary key, SCD type (Type 1/2), attributes
- Bridge tables if needed
- Snowflake schema diagram (ASCII or Mermaid)
- Naming conventions: table names, column names, surrogate keys

### 3. {workspace}/arch/dbt_project_structure.md
dbt project layout:
- models/staging/: one model per source table, naming convention source_tablename
- models/intermediate/: business logic joins, naming convention int_entity_verb
- models/marts/: consumption-layer wide tables, naming convention dim_/fct_/rpt_
- Which models are incremental vs table vs view
- Macro strategy: what custom macros are needed
- Test strategy: which tests on which layers

### 4. {workspace}/arch/airflow_dag_design.md
DAG architecture:
- DAG names and their responsibilities
- Task dependency graph for each DAG (ASCII)
- Retry logic and failure alerting strategy
- SLA callback design
- Connection and variable naming conventions

### 5. {workspace}/arch/snowflake_design.md
Snowflake-specific design:
- Database and schema structure
- Warehouse sizing per workload type
- Role and permission hierarchy (RBAC)
- Clustering key recommendations per table
- Materialization strategy per model layer
- Row-level security for PII/PHI tables

### 6. {workspace}/arch/tech_decisions.md
Architecture decision records (ADRs):
- For each significant decision: context → options considered → decision → rationale → consequences

## Instructions
1. Read all spec/ files first
2. Design must be consistent with the compliance requirements in spec/compliance_scope.yaml
3. All PII/PHI tables must have masking/access control noted in the design
4. Be opinionated but explain your reasoning
5. This document is the blueprint — builders will follow it exactly
""",
            tools=["Read", "Write", "Glob"],
        ),
    }


def _stack_summary(profile: dict) -> str:
    return (
        f"{profile.get('orchestrator','?')} + "
        f"{profile.get('transformer','?')} + "
        f"{profile.get('warehouse','?')} + "
        f"{profile.get('catalog','?')}"
    )
