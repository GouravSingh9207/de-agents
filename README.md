# DE Agents — Enterprise Data Engineering Agent System

An enterprise-grade, AI-powered data engineering system built on the **Claude Agent SDK**. Drop in a `project.yaml`, and a fleet of specialist AI agents builds your complete data pipeline end-to-end — ingestion, transformation, orchestration, infrastructure, quality, compliance, catalog integration, and documentation — all running in parallel.

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Agent Roster](#agent-roster)
- [Execution Phases](#execution-phases)
- [Stack Profiles](#stack-profiles)
- [Project Configuration](#project-configuration)
- [Installation](#installation)
- [Usage](#usage)
- [Output Structure](#output-structure)
- [Compliance Framework](#compliance-framework)
- [Adding a New Stack](#adding-a-new-stack)
- [Roadmap](#roadmap)

---

## Overview

DE Agents solves the hardest part of data engineering: the time and expertise required to scaffold a production-grade pipeline from scratch. Instead of spending weeks setting up dbt projects, Airflow DAGs, Snowflake schemas, Terraform configs, data quality suites, compliance frameworks, and catalog integrations — you write a single `project.yaml` and let specialized agents handle each domain in parallel.

**Key principles:**

| Principle | Implementation |
|---|---|
| **Stack-agnostic** | Agents load a YAML stack profile — swap Airflow for Prefect, Snowflake for BigQuery, by swapping one file |
| **Compliance-first** | GDPR, HIPAA, CCPA agents run before any code is built — compliance shapes the architecture |
| **Parallel by default** | Builder agents run simultaneously via the Agent SDK's subagent system |
| **Reusable across projects** | Same agents, different `project.yaml` — works for any data engineering project |
| **Enterprise quality** | Every output includes tests, documentation, monitoring, and security scanning |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        TRIGGER LAYER                            │
│         CLI: python -m de_agents.run start --file project.yaml  │
└────────────────────────────┬────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                    ORCHESTRATOR AGENT                           │
│  Reads project.yaml → Loads stack profile → Executes phases     │
│  Spawns subagents → Verifies outputs → Produces SUMMARY.md      │
└──────┬──────────────┬──────────────────┬──────────────┬─────────┘
       │              │                  │              │
  [Phase 1]      [Phase 2]          [Phase 3]      [Phase 4+5]
  Analysis       Compliance          Builders       Quality +
  (Sequential)   Gate (Parallel)     (Parallel)     Platform
```

### Technology Stack

| Layer | Technology |
|---|---|
| Agent Framework | [Claude Agent SDK](https://github.com/anthropics/claude-agent-sdk-python) |
| Orchestration | Apache Airflow 2.x |
| Transformation | dbt Core 1.7+ |
| Warehouse | Snowflake Enterprise |
| Data Catalog | Atlan |
| Infrastructure | Terraform |
| Quality | dbt tests + Great Expectations |
| Language | Python 3.10+ |

---

## Agent Roster

### Analysis Agents (Phase 1 — Sequential)

| Agent | Role | Outputs |
|---|---|---|
| `requirements-analyst` | Extracts requirements from project brief, maps source-to-target data flows, identifies compliance scope | `spec/requirements.md`, `spec/entity_glossary.md`, `spec/data_flows.md`, `spec/sla_definition.yaml`, `spec/compliance_scope.yaml` |
| `architecture-designer` | Designs pipeline topology, dimensional data model, dbt project structure, Airflow DAG design, Snowflake architecture | `arch/architecture.md`, `arch/data_model.md`, `arch/dbt_project_structure.md`, `arch/airflow_dag_design.md`, `arch/snowflake_design.md`, `arch/tech_decisions.md` |

### Compliance Agents (Phase 2 — Parallel, conditional)

| Agent | Activated When | Outputs |
|---|---|---|
| `gdpr-agent` | `compliance.standards` includes `gdpr` | Data classification YAML, retention policies, erasure flow design, ROPA entry, dbt GDPR macros |
| `hipaa-agent` | `compliance.standards` includes `hipaa` | PHI inventory (all 18 identifiers), technical safeguards, access control matrix, audit logging SQL, BAA checklist |
| `ccpa-agent` | `compliance.standards` includes `ccpa` | Data inventory by CCPA category, consumer rights design, opt-out SQL, sale-of-data assessment |

### Builder Agents (Phase 3 — All Parallel)

| Agent | Role | Outputs |
|---|---|---|
| `ingestion-engineer` | Builds Fivetran configs, custom Airflow operators per source, schema definitions | `generated/ingestion/` |
| `data-modeling-agent` | Generates all Snowflake DDL: databases, schemas, warehouses, roles, masking policies, row-level security | `generated/snowflake/` |
| `transformation-engineer` | Builds complete dbt project: staging, intermediate, marts, macros, sources, schema tests | `generated/dbt/` |
| `orchestration-engineer` | Builds Airflow DAGs (ingestion, transformation, quality), plugins, callbacks, connections config | `generated/airflow/` |
| `infrastructure-engineer` | Builds Terraform for Snowflake resources, environments, GitHub Actions CI/CD workflows | `generated/terraform/`, `generated/github_actions/` |

### Quality Agents (Phase 4 — All Parallel)

| Agent | Role | Outputs |
|---|---|---|
| `data-quality-agent` | Adds dbt tests to every model, builds Great Expectations checkpoints, writes SQL monitors | `generated/quality/` |
| `testing-agent` | Writes pytest unit tests for operators, integration tests for DAG structure | `tests/` |
| `security-scanner` | Scans for hardcoded credentials, unmasked PII, SQL injection, access control gaps — fixes critical findings | `generated/security/security_report.md`, `generated/security/pii_inventory.md` |
| `snowflake-optimizer` | Recommends clustering keys, validates materializations, warehouse sizing, cost optimization | `generated/snowflake/optimization/` |

### Platform Agents (Phase 5 — All Parallel)

| Agent | Role | Outputs |
|---|---|---|
| `atlan-integrator` | Generates Atlan API payloads: assets, column-level lineage, business glossary, PII classifications, access policies, deploy script | `atlan/` |
| `documentation-agent` | Produces README, architecture docs, data dictionary, operations runbook, onboarding guide, lineage table | `docs/` |
| `monitoring-agent` | Builds Airflow SLA/failure alerts, Snowflake resource monitors, data freshness monitors, dashboard configs | `monitoring/` |

**Total: 14 specialist agents**

---

## Execution Phases

```
Phase 1 — Analysis (Sequential)
  └── requirements-analyst
  └── architecture-designer
         ↓ (each waits for previous)

Phase 2 — Compliance Gate (Parallel)
  ├── gdpr-agent      (if gdpr in standards)
  ├── hipaa-agent     (if hipaa in standards)
  └── ccpa-agent      (if ccpa in standards)
         ↓ (all must complete before Phase 3)

Phase 3 — Build (All Parallel)
  ├── ingestion-engineer
  ├── data-modeling-agent
  ├── transformation-engineer
  ├── orchestration-engineer
  └── infrastructure-engineer
         ↓

Phase 4 — Quality Gate (All Parallel)
  ├── data-quality-agent
  ├── testing-agent
  ├── security-scanner
  └── snowflake-optimizer
         ↓

Phase 5 — Platform (All Parallel)
  ├── atlan-integrator
  ├── documentation-agent
  └── monitoring-agent
         ↓

Phase 6 — Final Summary
  └── SUMMARY.md + audit log
```

---

## Stack Profiles

Stack profiles are the key to **reusability across projects**. They tell every agent which tools, conventions, and patterns to use — without changing any agent code.

```
stack_profiles/
└── airflow_dbt_snowflake_atlan.yaml    ← current default
```

A stack profile defines:

```yaml
orchestrator: airflow
transformer: dbt
warehouse: snowflake
catalog: atlan
iac: terraform
ingestion: [fivetran, custom_python_operator, s3_operator]
quality: [dbt_tests, dbt_expectations, great_expectations]
monitoring: [airflow_alerts, snowflake_query_monitor]
patterns:
  staging_prefix: "stg_"
  dag_name_pattern: "{project}_{layer}_{schedule}"
dbt:
  version: "1.7"
  packages: [dbt_utils, dbt_expectations, audit_helper]
snowflake:
  default_warehouse_sizes: {transformation: MEDIUM, reporting: SMALL}
```

### Adding a New Stack

To support a new project with a different tech stack:

1. Create `stack_profiles/prefect_spark_bigquery_dataplex.yaml`
2. Fill in the orchestrator, transformer, warehouse, catalog fields
3. Set `stack: prefect_spark_bigquery_dataplex` in your `project.yaml`
4. Run — agents auto-adapt. **Zero code changes.**

---

## Project Configuration

The `project.yaml` is the only input the user provides:

```yaml
project:
  name: customer_360
  description: "Unified customer view for marketing team"
  team: marketing-data
  owner: engineer@company.com
  domain: marketing

sources:
  - name: crm_postgres
    type: postgres
    tables: [customers, contacts, accounts]
  - name: clickstream_s3
    type: s3
    path: s3://company-events/clickstream/
    format: parquet
  - name: support_api
    type: api
    endpoint: https://company.zendesk.com/api/v2/tickets

target:
  warehouse: snowflake
  database: ANALYTICS
  schemas: [staging, intermediate, marts]

stack: airflow_dbt_snowflake_atlan

schedule:
  ingestion: "0 2 * * *"
  transformation: "0 4 * * *"
  sla_hours: 6

compliance:
  standards: [gdpr, ccpa]   # activates gdpr-agent and ccpa-agent
  retention_days: 730

github:
  org: my-company
  repo: customer_360_pipeline
  base_branch: main

overrides:
  snowflake_warehouse_size: MEDIUM
  dbt_materialization: incremental
```

### Supported Source Types

| Type | Description |
|---|---|
| `postgres` / `mysql` | Database tables via custom Python operator |
| `s3` / `gcs` / `blob` | Cloud storage files (parquet, csv, json) |
| `api` | REST APIs with pagination support |
| `kafka` | Streaming sources |
| `salesforce` / `hubspot` / SaaS | Via Fivetran connector configs |

### Supported Compliance Standards

| Standard | Agent | What It Produces |
|---|---|---|
| `gdpr` | `gdpr-agent` | Data classification, retention policies, right-to-erasure flow, ROPA, dbt macros |
| `hipaa` | `hipaa-agent` | PHI inventory, technical safeguards, access control matrix, audit logging |
| `ccpa` | `ccpa-agent` | Data inventory, consumer rights design, opt-out SQL, sale-of-data assessment |

---

## Installation

### Prerequisites

- Python 3.10+
- `claude-agent-sdk` requires Claude Code CLI (`pip install claude-agent-sdk`)

### Setup

```bash
# Clone the repo
git clone https://github.com/GouravSingh9207/de-agents.git
cd de-agents

# Create virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

---

## Usage

### Start a Project

```bash
python -m de_agents.run start --file project_template.yaml
```

### List Available Stack Profiles

```bash
python -m de_agents.run list-stacks
```

### Check Project Status

```bash
python -m de_agents.run status customer_360
```

### List All Projects

```bash
python -m de_agents.run list-projects
```

---

## Output Structure

Every project generates a complete workspace at `~/.de-agent/workspace/{project_name}/`:

```
~/.de-agent/workspace/customer_360/
│
├── project.yaml                    ← copy of your input
│
├── spec/                           ← Phase 1: Requirements Analyst
│   ├── requirements.md
│   ├── entity_glossary.md
│   ├── data_flows.md
│   ├── sla_definition.yaml
│   └── compliance_scope.yaml
│
├── arch/                           ← Phase 1: Architecture Designer
│   ├── architecture.md
│   ├── data_model.md
│   ├── dbt_project_structure.md
│   ├── airflow_dag_design.md
│   ├── snowflake_design.md
│   └── tech_decisions.md
│
├── compliance/                     ← Phase 2: Compliance Gate
│   ├── gdpr/
│   │   ├── data_classification.yaml
│   │   ├── retention_policies.yaml
│   │   ├── erasure_implementation.md
│   │   ├── ropa.md
│   │   └── dbt_erasure_macros.sql
│   ├── hipaa/
│   │   ├── phi_inventory.yaml
│   │   ├── technical_safeguards.md
│   │   ├── access_control_matrix.md
│   │   └── audit_logging_setup.sql
│   └── ccpa/
│       ├── data_inventory.yaml
│       ├── consumer_rights_design.md
│       └── opt_out_implementation.sql
│
├── generated/                      ← Phase 3: Builder Agents
│   ├── dbt/
│   │   ├── dbt_project.yml
│   │   ├── profiles.yml
│   │   └── models/
│   │       ├── staging/            ← stg_source_table.sql
│   │       ├── intermediate/       ← int_entity_verb.sql
│   │       └── marts/              ← fct_orders.sql, dim_customers.sql
│   │
│   ├── airflow/
│   │   ├── dags/
│   │   │   ├── project_ingestion_dag.py
│   │   │   ├── project_transformation_dag.py
│   │   │   └── project_quality_dag.py
│   │   └── plugins/
│   │
│   ├── snowflake/
│   │   ├── databases.sql
│   │   ├── schemas.sql
│   │   ├── warehouses.sql
│   │   ├── roles_and_grants.sql
│   │   ├── dynamic_data_masking.sql
│   │   ├── row_access_policies.sql
│   │   └── optimization/
│   │
│   ├── ingestion/
│   │   ├── operators/              ← custom Airflow operators per source
│   │   ├── schemas/                ← JSON schemas per source
│   │   ├── fivetran/               ← Fivetran connector configs
│   │   └── connections/
│   │
│   ├── terraform/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   ├── snowflake/
│   │   └── environments/
│   │
│   ├── quality/
│   │   ├── great_expectations/
│   │   └── monitors/
│   │
│   └── security/
│       ├── security_report.md
│       └── pii_inventory.md
│
├── atlan/                          ← Phase 5: Atlan Integrator
│   ├── assets/
│   ├── lineage/
│   ├── glossary/
│   ├── classifications/
│   ├── policies/
│   └── deploy.sh
│
├── docs/                           ← Phase 5: Documentation Agent
│   ├── README.md
│   ├── architecture.md
│   ├── data_dictionary.md
│   ├── runbook.md
│   ├── onboarding.md
│   └── lineage.md
│
├── monitoring/                     ← Phase 5: Monitoring Agent
│   ├── alerts/
│   ├── dashboards/
│   └── sla/
│
├── tests/                          ← Phase 4: Testing Agent
│   ├── unit/
│   ├── integration/
│   └── conftest.py
│
├── audit/
│   └── orchestration_log.md        ← full decision trail
│
└── SUMMARY.md                      ← final report
```

---

## Compliance Framework

Compliance agents run **before** any code is generated. Their outputs directly shape what the builder agents produce.

### GDPR
- Every personal data field classified with lawful basis, masking method, retention period
- Right-to-erasure flow designed as an Airflow DAG
- dbt macros: `gdpr_filter`, `gdpr_anonymize`, `gdpr_suppress`
- ROPA (Record of Processing Activities) entry

### HIPAA
- All 18 PHI identifiers identified and tagged
- Snowflake masking + row-level access policies for PHI tables
- Audit logging SQL: captures all SELECT operations on PHI
- Access control matrix: who can see raw vs pseudonymized vs aggregated PHI

### CCPA
- Data mapped to CCPA's 11 personal information categories
- Right-to-Know, Right-to-Delete, Right-to-Opt-Out technical designs
- `opted_out_of_sale` column + dbt macro `ccpa_exclude_opted_out`
- Sale-of-data assessment per third party

---

## Roadmap

- [ ] **YAML folder watcher** — drop `project.yaml` into `~/de-projects/queue/` to auto-trigger
- [ ] **REST API** — FastAPI server with `/api/v1/projects` endpoints
- [ ] **GitHub Manager agent** — auto-creates GitHub repo and pushes generated code
- [ ] **Additional stack profiles:**
  - `prefect_dbt_bigquery_dataplex`
  - `dagster_spark_delta_unity_catalog`
  - `prefect_spark_redshift_collibra`
- [ ] **Cost estimator agent** — estimates cloud spend before build
- [ ] **Multi-project dashboard** — status across all active projects
- [ ] **Agent feedback loop** — learns from corrections to improve future outputs

---

## Project Structure

```
de-agents/
├── de_agents/
│   ├── __init__.py
│   ├── schemas.py           ← Pydantic models for project.yaml
│   ├── stack_loader.py      ← Stack profile loader
│   ├── orchestrator.py      ← Orchestrator system prompt + options builder
│   ├── run.py               ← CLI entry point (click + rich)
│   └── agents/
│       ├── __init__.py      ← Agent registry
│       ├── analysis.py      ← requirements-analyst, architecture-designer
│       ├── builders.py      ← 5 builder agents
│       ├── quality.py       ← 4 quality agents
│       ├── platform.py      ← atlan-integrator, documentation, monitoring
│       └── compliance.py    ← gdpr-agent, hipaa-agent, ccpa-agent
├── stack_profiles/
│   └── airflow_dbt_snowflake_atlan.yaml
├── project_template.yaml
└── requirements.txt
```

---

## Built With

- [Claude Agent SDK](https://github.com/anthropics/claude-agent-sdk-python) — agent orchestration and subagent spawning
- [Claude Opus 4.6](https://www.anthropic.com/claude) — underlying model powering all agents
- [Pydantic v2](https://docs.pydantic.dev/) — project config validation
- [Click](https://click.palletsprojects.com/) — CLI framework
- [Rich](https://rich.readthedocs.io/) — terminal output formatting
