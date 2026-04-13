"""
Pydantic models for project.yaml validation.
The project.yaml is the single input the user provides to start a project.
"""

from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field


class SourceConfig(BaseModel):
    name: str
    type: str  # postgres, s3, bigquery, mysql, api, kafka, etc.
    tables: Optional[list[str]] = None
    path: Optional[str] = None
    format: Optional[str] = None  # parquet, csv, json
    endpoint: Optional[str] = None
    description: Optional[str] = None


class TargetConfig(BaseModel):
    warehouse: str  # snowflake, bigquery, redshift, databricks
    database: str
    schemas: list[str] = ["staging", "intermediate", "marts"]


class ScheduleConfig(BaseModel):
    ingestion: str = "0 2 * * *"
    transformation: str = "0 4 * * *"
    sla_hours: int = 6


class ComplianceConfig(BaseModel):
    standards: list[str] = Field(default_factory=list)  # gdpr, hipaa, ccpa
    data_domains: list[str] = Field(default_factory=list)  # pii, phi
    retention_days: int = 365


class GitHubConfig(BaseModel):
    org: str
    repo: str
    base_branch: str = "main"


class OverridesConfig(BaseModel):
    snowflake_warehouse_size: Optional[str] = None
    dbt_materialization: Optional[str] = None
    spark_cluster_size: Optional[str] = None
    extra_packages: Optional[list[str]] = None


class ProjectMeta(BaseModel):
    name: str
    description: str
    team: Optional[str] = None
    owner: Optional[str] = None
    domain: Optional[str] = None


class ProjectConfig(BaseModel):
    project: ProjectMeta
    sources: list[SourceConfig]
    target: TargetConfig
    stack: str  # references a stack profile name e.g. airflow_dbt_snowflake_atlan
    schedule: ScheduleConfig = Field(default_factory=ScheduleConfig)
    compliance: ComplianceConfig = Field(default_factory=ComplianceConfig)
    github: GitHubConfig
    overrides: OverridesConfig = Field(default_factory=OverridesConfig)
