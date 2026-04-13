"""
Entry point for the DE Agent system.

Usage:
  python -m de_agents.run --file project.yaml
  python -m de_agents.run --file project.yaml --watch
  python -m de_agents.run --list-stacks
"""

from __future__ import annotations
import asyncio
import os
import sys
import json
from pathlib import Path
from datetime import datetime

import anyio
import click
import yaml
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import print as rprint

from claude_agent_sdk import query, ResultMessage, AssistantMessage, TextBlock, SystemMessage

from de_agents.schemas import ProjectConfig
from de_agents.stack_loader import load_stack_profile, list_available_stacks
from de_agents.orchestrator import build_orchestrator_options, build_orchestrator_prompt
from de_agents.agents import get_all_agents

console = Console()

WORKSPACE_BASE = Path.home() / ".de-agent" / "workspace"


def get_workspace(project_name: str) -> Path:
    """Create and return the workspace directory for a project."""
    workspace = WORKSPACE_BASE / project_name
    workspace.mkdir(parents=True, exist_ok=True)

    # Create subdirectory structure
    for subdir in [
        "spec", "arch", "compliance/gdpr", "compliance/hipaa", "compliance/ccpa",
        "generated/dbt/models/staging", "generated/dbt/models/intermediate",
        "generated/dbt/models/marts", "generated/dbt/macros", "generated/dbt/tests",
        "generated/airflow/dags", "generated/airflow/plugins",
        "generated/snowflake/tables", "generated/snowflake/optimization",
        "generated/ingestion/operators", "generated/ingestion/schemas",
        "generated/ingestion/fivetran", "generated/ingestion/connections",
        "generated/terraform/snowflake", "generated/terraform/environments",
        "generated/quality/great_expectations/checkpoints",
        "generated/quality/great_expectations/expectations",
        "generated/quality/monitors", "generated/quality/dbt_tests",
        "generated/security", "atlan/assets", "atlan/lineage",
        "atlan/glossary", "atlan/classifications", "atlan/policies",
        "docs/compliance", "monitoring/alerts", "monitoring/dashboards",
        "monitoring/sla", "tests/unit", "tests/integration", "audit",
    ]:
        (workspace / subdir).mkdir(parents=True, exist_ok=True)

    return workspace


def load_project_config(file_path: Path) -> tuple[ProjectConfig, dict]:
    """Load and validate project.yaml. Returns (pydantic model, raw dict)."""
    with open(file_path) as f:
        raw = yaml.safe_load(f)

    config = ProjectConfig(**raw)
    return config, raw


def copy_project_yaml(source: Path, workspace: Path) -> None:
    """Copy project.yaml into the workspace so agents can read it."""
    import shutil
    shutil.copy2(source, workspace / "project.yaml")


async def run_project(project_file: Path) -> None:
    """Main async runner for a single project."""

    # ── Load and validate ──────────────────────────────────────────────────
    console.print(Panel(
        f"[bold cyan]DE Agent System[/bold cyan]\n"
        f"Loading project: [yellow]{project_file}[/yellow]",
        border_style="cyan"
    ))

    try:
        config, raw_config = load_project_config(project_file)
    except Exception as e:
        console.print(f"[red]❌ Failed to load project.yaml: {e}[/red]")
        sys.exit(1)

    project_name = config.project.name
    stack_name = config.stack

    console.print(f"✅ Project: [bold]{project_name}[/bold]")
    console.print(f"✅ Stack:   [bold]{stack_name}[/bold]")
    console.print(f"✅ Compliance: [bold]{', '.join(config.compliance.standards) or 'None'}[/bold]")

    # ── Load stack profile ──────────────────────────────────────────────────
    try:
        stack_profile = load_stack_profile(stack_name)
    except FileNotFoundError as e:
        console.print(f"[red]❌ {e}[/red]")
        console.print(f"Available stacks: {list_available_stacks()}")
        sys.exit(1)

    console.print(f"✅ Stack profile loaded: [dim]{stack_name}[/dim]")

    # ── Setup workspace ────────────────────────────────────────────────────
    workspace = get_workspace(project_name)
    copy_project_yaml(project_file, workspace)
    console.print(f"✅ Workspace: [dim]{workspace}[/dim]")

    # ── Build agent registry ───────────────────────────────────────────────
    agents = get_all_agents(stack_profile, raw_config, str(workspace))
    console.print(f"✅ Agents registered: [bold]{len(agents)}[/bold] specialist agents")
    for name in sorted(agents.keys()):
        console.print(f"   [dim]• {name}[/dim]")

    # ── Build orchestrator options ─────────────────────────────────────────
    options = build_orchestrator_options(stack_profile, raw_config, str(workspace), agents)
    prompt = build_orchestrator_prompt(raw_config, str(workspace))

    console.print("\n[bold green]🚀 Starting orchestration...[/bold green]\n")

    start_time = datetime.now()
    turn_count = 0

    # ── Run the orchestrator ───────────────────────────────────────────────
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, SystemMessage):
            if message.subtype == "init":
                session_id = message.data.get("session_id", "unknown")
                console.print(f"[dim]Session: {session_id}[/dim]")

        elif isinstance(message, AssistantMessage):
            turn_count += 1
            for block in message.content:
                if isinstance(block, TextBlock) and block.text.strip():
                    # Print orchestrator status updates (truncated for readability)
                    text = block.text.strip()
                    if len(text) > 300:
                        text = text[:300] + "..."
                    console.print(f"[dim cyan][Turn {turn_count}][/dim cyan] {text}")

        elif isinstance(message, ResultMessage):
            elapsed = datetime.now() - start_time
            console.print("\n" + "─" * 60)
            console.print(Panel(
                f"[bold green]✅ Orchestration Complete[/bold green]\n\n"
                f"Project: [bold]{project_name}[/bold]\n"
                f"Time elapsed: [bold]{elapsed}[/bold]\n"
                f"Turns: [bold]{turn_count}[/bold]\n\n"
                f"[yellow]Output workspace:[/yellow] {workspace}\n"
                f"[yellow]Review:[/yellow] {workspace}/SUMMARY.md",
                border_style="green"
            ))

            # Print the result summary
            if message.result:
                console.print("\n[bold]Orchestrator Final Report:[/bold]")
                console.print(message.result[:2000])


@click.group()
def cli():
    """DE Agent — Enterprise Data Engineering Agent System"""
    pass


@cli.command()
@click.option("--file", "-f", required=True, type=click.Path(exists=True, path_type=Path),
              help="Path to project.yaml")
def start(file: Path):
    """Start a data engineering project from a project.yaml file."""
    anyio.run(run_project, file)


@cli.command(name="list-stacks")
def list_stacks():
    """List all available stack profiles."""
    stacks = list_available_stacks()
    console.print("[bold]Available stack profiles:[/bold]")
    for s in stacks:
        console.print(f"  • {s}")


@cli.command()
@click.argument("project_name")
def status(project_name: str):
    """Check the status of a running or completed project."""
    workspace = WORKSPACE_BASE / project_name
    if not workspace.exists():
        console.print(f"[red]Project '{project_name}' not found[/red]")
        sys.exit(1)

    summary = workspace / "SUMMARY.md"
    if summary.exists():
        console.print(summary.read_text())
    else:
        console.print(f"[yellow]Project in progress. Workspace: {workspace}[/yellow]")

        # Show what's been generated so far
        generated = workspace / "generated"
        if generated.exists():
            total_files = sum(1 for _ in generated.rglob("*") if _.is_file())
            console.print(f"Files generated so far: {total_files}")


@cli.command(name="list-projects")
def list_projects():
    """List all projects in the workspace."""
    if not WORKSPACE_BASE.exists():
        console.print("[yellow]No projects found.[/yellow]")
        return

    projects = [d for d in WORKSPACE_BASE.iterdir() if d.is_dir()]
    if not projects:
        console.print("[yellow]No projects found.[/yellow]")
        return

    console.print("[bold]Projects:[/bold]")
    for p in sorted(projects):
        summary_exists = (p / "SUMMARY.md").exists()
        status_icon = "✅" if summary_exists else "🔄"
        console.print(f"  {status_icon} {p.name}")


def main():
    cli()


if __name__ == "__main__":
    main()
