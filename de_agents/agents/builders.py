"""
Phase 3 — Builder Agents (run in parallel)

IngestionEngineer      → builds ingestion connectors / operators
DataModelingAgent      → builds Snowflake DDL schemas
TransformationEngineer → builds dbt models, macros, sources
OrchestrationEngineer  → builds Airflow DAGs
InfrastructureEngineer → builds Terraform configs
"""

from __future__ import annotations
from claude_agent_sdk import AgentDefinition


def get_builder_agents(
    stack_profile: dict,
    project_config: dict,
    workspace: str,
) -> dict[str, AgentDefinition]:

    project_name = project_config.get("project", {}).get("name", "unknown")
    target = project_config.get("target", {})
    sources = project_config.get("sources", [])
    schedule = project_config.get("schedule", {})
    compliance = project_config.get("compliance", {}).get("standards", [])
    overrides = project_config.get("overrides", {})

    stack = _stack_summary(stack_profile)
    wh_size = overrides.get("snowflake_warehouse_size", "MEDIUM")
    dbt_mat = overrides.get("dbt_materialization", "incremental")
    ingestion_methods = stack_profile.get("ingestion", [])

    return {
        "ingestion-engineer": AgentDefinition(
            description=(
                "Senior Data Ingestion Engineer. "
                "Builds production-ready data ingestion code: Fivetran configs, "
                "custom Airflow Python operators, schema definitions, and connection configs "
                "for all project sources."
            ),
            prompt=f"""You are a Senior Data Ingestion Engineer.

## Context
- Project: {project_name}
- Stack: {stack}
- Workspace: {workspace}
- Sources: {[s.get('name') for s in sources]}
- Ingestion methods available: {ingestion_methods}
- Compliance: {compliance}

## Prerequisites
Read {workspace}/arch/architecture.md and {workspace}/spec/requirements.md first.
Read {workspace}/spec/compliance_scope.yaml to understand which sources contain PII/PHI.

## Your Job
Build the ingestion layer. Write all files to {workspace}/generated/ingestion/

### For each source in project.yaml:

**If source type is a SaaS connector (Salesforce, HubSpot, etc.):**
- Create {workspace}/generated/ingestion/fivetran/{{source_name}}_connector.yaml
  - connector_type, schema_prefix, sync_frequency, table_selection

**If source type is postgres/mysql/database:**
- Create {workspace}/generated/ingestion/operators/{{source_name}}_operator.py
  - Custom Airflow Python operator using SQLAlchemy
  - Incremental logic using watermark column
  - Error handling and retry logic
  - Schema evolution detection

**If source type is s3/gcs/blob:**
- Create {workspace}/generated/ingestion/operators/{{source_name}}_operator.py
  - Airflow operator using appropriate SDK (boto3/gcloud)
  - File discovery pattern matching
  - Schema inference for parquet/csv/json
  - Partitioning handling

**If source type is API/REST:**
- Create {workspace}/generated/ingestion/operators/{{source_name}}_operator.py
  - Airflow operator with pagination support
  - Rate limiting and exponential backoff
  - Response flattening logic

### For all sources:
- {workspace}/generated/ingestion/schemas/{{source_name}}_schema.json
  - JSON Schema of the raw source data
  - Field types, nullability, primary keys

- {workspace}/generated/ingestion/connections/connections_config.yaml
  - Airflow connection IDs and types (no credentials — reference env vars/secrets manager)
  - Connection naming: source_type_source_name

## PII Handling
Check compliance_scope.yaml. For any field marked as PII or PHI:
- Add a comment in the code: # PII: mask before loading
- Do NOT load raw PII into staging — use masking or tokenization function
- Document masking approach in a comment block

## Code Standards
- Python code: type hints, docstrings, logging, error handling
- No hardcoded credentials — use Airflow Variables or env vars
- All operators must be idempotent
- Include example usage in docstring
""",
            tools=["Read", "Write", "Glob", "Grep"],
        ),

        "data-modeling-agent": AgentDefinition(
            description=(
                "Senior Data Modeler. "
                "Designs and generates Snowflake DDL for all database objects: "
                "raw, staging, intermediate, and mart schemas with proper RBAC, "
                "clustering, and security policies for PII/PHI fields."
            ),
            prompt=f"""You are a Senior Data Modeler specializing in Snowflake.

## Context
- Project: {project_name}
- Stack: {stack}
- Workspace: {workspace}
- Target database: {target.get('database', 'ANALYTICS')}
- Target schemas: {target.get('schemas', ['staging', 'intermediate', 'marts'])}
- Warehouse size: {wh_size}
- Compliance: {compliance}

## Prerequisites
Read {workspace}/arch/data_model.md and {workspace}/arch/snowflake_design.md
Read {workspace}/spec/compliance_scope.yaml for PII/PHI field classification

## Your Job
Generate all Snowflake DDL. Write to {workspace}/generated/snowflake/

### 1. {workspace}/generated/snowflake/databases.sql
- CREATE DATABASE statements for RAW, DEV, STAGING, PROD environments
- USE ROLE, CREATE DATABASE with DATA_RETENTION_TIME_IN_DAYS

### 2. {workspace}/generated/snowflake/schemas.sql
- CREATE SCHEMA for: raw, staging, intermediate, marts, audit
- Schema-level DATA_RETENTION settings

### 3. {workspace}/generated/snowflake/warehouses.sql
- CREATE WAREHOUSE for: ingestion, transformation, reporting, admin
- Sizes based on workload (use {wh_size} as baseline for transformation)
- AUTO_SUSPEND = 60, AUTO_RESUME = TRUE

### 4. {workspace}/generated/snowflake/roles_and_grants.sql
- CREATE ROLE hierarchy: sysadmin → db_admin → data_engineer → analyst → reader
- GRANT statements per role per schema
- For PII/PHI schemas: restrict SELECT to phi_reader role only

### 5. {workspace}/generated/snowflake/tables/raw_*.sql
- One file per source, CREATE TABLE in RAW schema
- All columns VARCHAR initially (raw layer is schema-on-read)
- Include: _loaded_at TIMESTAMP, _source_file VARCHAR, _batch_id VARCHAR

### 6. {workspace}/generated/snowflake/row_access_policies.sql
- ROW ACCESS POLICY for any table with PII/PHI
- Policy: only users with phi_reader role can see unmasked phi columns
- Apply policy to relevant tables

### 7. {workspace}/generated/snowflake/dynamic_data_masking.sql
- MASKING POLICY for email, phone, SSN, DOB, etc.
- Full mask for non-privileged roles: SHA2(email, 256)
- Partial mask for analyst roles: LEFT(email, 3) || '***'
- Apply policies to specific columns in staging tables

### 8. {workspace}/generated/snowflake/monitoring_queries.sql
- Query history monitoring for data freshness
- Credit usage by warehouse
- Failed login attempts
- Large query alerting thresholds

## Standards
- All CREATE statements use CREATE OR REPLACE ... with comment blocks
- All tables have a comment explaining the grain
- PII columns have a comment: -- MASKED: see masking policy {{policy_name}}
- Include a setup.sql that runs all files in correct order
""",
            tools=["Read", "Write", "Glob"],
        ),

        "transformation-engineer": AgentDefinition(
            description=(
                "Senior Analytics Engineer. "
                "Builds the complete dbt project: staging models, intermediate models, "
                "mart models, macros, sources.yaml, schema.yaml, seeds, and dbt_project.yml. "
                "Follows dbt best practices and the architecture design."
            ),
            prompt=f"""You are a Senior Analytics Engineer with deep dbt expertise.

## Context
- Project: {project_name}
- Stack: {stack}
- Workspace: {workspace}
- Default materialization: {dbt_mat}
- Target: {target.get('warehouse','snowflake')}.{target.get('database','ANALYTICS')}
- Compliance: {compliance}

## Prerequisites
Read ALL files in:
- {workspace}/arch/data_model.md
- {workspace}/arch/dbt_project_structure.md
- {workspace}/spec/requirements.md
- {workspace}/spec/compliance_scope.yaml
- {workspace}/generated/snowflake/ (for schema names)

## Your Job
Build the complete dbt project. Write to {workspace}/generated/dbt/

### 1. {workspace}/generated/dbt/dbt_project.yml
- project name, version, profile
- model paths and materialization config per layer:
  - staging: view
  - intermediate: ephemeral (or view)
  - marts: {dbt_mat} (table for dimensions, {dbt_mat} for facts)
- vars: project_name, start_date, target_schema

### 2. {workspace}/generated/dbt/profiles.yml
- Snowflake connection profile
- Uses env vars: SNOWFLAKE_ACCOUNT, SNOWFLAKE_USER, SNOWFLAKE_PASSWORD
- target: dev | prod with different warehouses

### 3. {workspace}/generated/dbt/models/staging/sources.yml
- One source per ingestion source
- Freshness checks based on SLA from spec/sla_definition.yaml
- loader: fivetran or custom
- loaded_at_field: _loaded_at

### 4. {workspace}/generated/dbt/models/staging/stg_{{source}}_{{table}}.sql
- One model per source table
- Cast all columns to proper types
- Rename to snake_case
- Add surrogate key using dbt_utils.generate_surrogate_key
- Apply masking macro to PII fields
- Add _loaded_at, _updated_at metadata columns

### 5. {workspace}/generated/dbt/models/intermediate/int_{{entity}}_{{verb}}.sql
- Business logic joins between staging models
- Deduplication logic
- Derived metrics
- SCD Type 2 logic where applicable

### 6. {workspace}/generated/dbt/models/marts/
- fct_{{entity}}.sql — fact tables (grain: one row per event/transaction)
- dim_{{entity}}.sql — dimension tables (SCD2 where needed)
- rpt_{{name}}.sql — reporting aggregates

### 7. {workspace}/generated/dbt/macros/
- generate_surrogate_key.sql — wraps dbt_utils
- mask_pii.sql — applies SHA256 or tokenization to PII fields
- get_current_env.sql — returns dev/staging/prod based on target
- incremental_predicate.sql — standard incremental filter logic

### 8. {workspace}/generated/dbt/models/staging/schema.yml
- All staging model column descriptions
- Tests: not_null, unique on PKs
- Tests: accepted_values for status/type columns
- Tests: relationships to source tables

### 9. {workspace}/generated/dbt/models/marts/schema.yml
- All mart column descriptions
- Tests: not_null, unique on surrogate keys
- Tests: relationships between facts and dims

## Standards
- Every model has a header comment: purpose, grain, upstream sources
- Every PII column uses mask_pii macro with column name and compliance standard
- No hardcoded dates — use var('start_date') or dbt's is_incremental()
- All joins include a comment explaining the join key logic
""",
            tools=["Read", "Write", "Glob", "Grep"],
        ),

        "orchestration-engineer": AgentDefinition(
            description=(
                "Senior Data Platform Engineer specializing in Airflow. "
                "Builds production-grade Airflow DAGs, plugins, connections config, "
                "SLA callbacks, and alerting hooks for the complete pipeline."
            ),
            prompt=f"""You are a Senior Data Platform Engineer specializing in Apache Airflow.

## Context
- Project: {project_name}
- Stack: {stack}
- Workspace: {workspace}
- Ingestion schedule: {schedule.get('ingestion', '0 2 * * *')}
- Transformation schedule: {schedule.get('transformation', '0 4 * * *')}
- SLA hours: {schedule.get('sla_hours', 6)}

## Prerequisites
Read:
- {workspace}/arch/airflow_dag_design.md
- {workspace}/arch/architecture.md
- {workspace}/spec/sla_definition.yaml
- {workspace}/generated/ingestion/ (to understand available operators)

## Your Job
Build all Airflow artifacts. Write to {workspace}/generated/airflow/

### 1. {workspace}/generated/airflow/dags/{{project_name}}_ingestion_dag.py
Ingestion DAG:
- schedule_interval matching ingestion cron
- start_date, catchup=False, max_active_runs=1
- Tasks for each source (use operators from ingestion-engineer)
- PythonOperator or custom operator per source
- Task dependencies in correct order
- SLA: datetime.timedelta(hours={schedule.get('sla_hours', 6)})
- sla_miss_callback pointing to alert function
- on_failure_callback pointing to alert function

### 2. {workspace}/generated/airflow/dags/{{project_name}}_transformation_dag.py
Transformation DAG (dbt):
- Triggered after ingestion DAG completes (ExternalTaskSensor or TriggerDagRunOperator)
- schedule_interval matching transformation cron
- DbtRunOperator for staging → intermediate → marts (in order)
- DbtTestOperator after each layer
- On dbt test failure: send alert AND raise AirflowException

### 3. {workspace}/generated/airflow/dags/{{project_name}}_quality_dag.py
Data quality DAG:
- Runs after transformation DAG
- Great Expectations checkpoint runner (PythonOperator)
- Custom quality checks as SQL operators against Snowflake
- Alert on any quality failure

### 4. {workspace}/generated/airflow/plugins/{{project_name}}_operators.py
Custom operators:
- Base class with retry logic and logging
- SlackAlertOperator for failure notifications
- SnowflakeQueryOperator wrapper with query logging
- DbtOperator wrapper with dbt cloud or CLI support

### 5. {workspace}/generated/airflow/plugins/callbacks.py
Callback functions:
- on_failure_callback(context): sends Slack/email with task name, dag, error, run_id
- sla_miss_callback(dag, task_list, blocking_task_list, slas, blocking_tis):
  sends alert with SLA breach details
- on_success_callback(context): logs success metrics

### 6. {workspace}/generated/airflow/connections/connections.yaml
Connection definitions (no credentials):
- Connection ID, type, host template
- Note: "Set credentials via Airflow Secrets Backend or env vars"

### 7. {workspace}/generated/airflow/variables/variables.yaml
Airflow variable definitions:
- project_name, dbt_project_dir, snowflake_database, snowflake_schema
- alert_slack_channel, alert_email_list

## Code Standards
- All DAGs have docstrings explaining purpose, schedule, dependencies
- All operators use xcom_push for passing task metadata
- Retry: retries=3, retry_delay=timedelta(minutes=5)
- All tasks tagged: ['project:{project_name}', 'env:{{{{ var.value.env }}}}']
- Use Airflow variables, not hardcoded values
""",
            tools=["Read", "Write", "Glob"],
        ),

        "infrastructure-engineer": AgentDefinition(
            description=(
                "Senior Infrastructure Engineer (Terraform). "
                "Builds IaC for Snowflake resources, Airflow deployment, "
                "secrets management, and CI/CD workflows."
            ),
            prompt=f"""You are a Senior Infrastructure Engineer specializing in Terraform and cloud data platforms.

## Context
- Project: {project_name}
- Stack: {stack}
- Workspace: {workspace}
- Compliance: {compliance}

## Prerequisites
Read:
- {workspace}/arch/snowflake_design.md
- {workspace}/generated/snowflake/ (for all resource definitions)

## Your Job
Build all Terraform infrastructure. Write to {workspace}/generated/terraform/

### 1. {workspace}/generated/terraform/main.tf
- terraform block with required_providers: snowflake, github, random
- Provider configs using env vars (no hardcoded credentials)

### 2. {workspace}/generated/terraform/snowflake/
- databases.tf: Snowflake database resources
- schemas.tf: Snowflake schema resources
- warehouses.tf: Snowflake warehouse resources (one per role)
- roles.tf: All roles and role grants
- users.tf: Service account users for Airflow, dbt, Atlan
- masking_policies.tf: Dynamic data masking policies
- row_access_policies.tf: Row-level security policies

### 3. {workspace}/generated/terraform/variables.tf
- snowflake_account, snowflake_region, snowflake_org
- environment (dev/staging/prod)
- project_name, owner_team
- All sensitive vars marked sensitive = true

### 4. {workspace}/generated/terraform/outputs.tf
- Snowflake database name, schema names, warehouse names
- Service account names for downstream use

### 5. {workspace}/generated/terraform/environments/
- dev.tfvars: Development environment values
- staging.tfvars: Staging values
- prod.tfvars: Production values (with stricter warehouse sizes, retention)

### 6. {workspace}/generated/github_actions/
- ci.yml: On PR — run dbt compile, dbt test (in dev), Terraform plan
- cd.yml: On merge to main — Terraform apply, dbt run in staging
- compliance.yml: On every push — run PII scanner, check for hardcoded secrets

## Standards
- All resources tagged: project, environment, owner, managed_by=terraform
- Use terraform workspaces for environment separation
- All sensitive outputs wrapped in nonsensitive() where appropriate
- Include README in each module directory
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
