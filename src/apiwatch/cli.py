"""CLI interface for apiwatch — API Contract Testing & Health Monitor."""
import sys
import asyncio
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.panel import Panel
from rich.text import Text
from rich import print as rprint

from . import __version__
from .contract import ContractParser, ContractParseError
from .runner import TestRunner, RunnerError
from .models import TestStatus, ScanReport


console = Console()


def print_banner():
    """Print the apiwatch banner."""
    banner = Text()
    banner.append("🔍 apiwatch", style="bold cyan")
    banner.append(f" v{__version__}", style="dim")
    banner.append(" — API Contract Testing & Health Monitor", style="white")
    console.print(Panel(banner, border_style="cyan"))


def print_summary(report: ScanReport):
    """Print a summary of the scan results."""
    from rich.table import Table

    # Results table
    table = Table(title="Test Results", show_lines=True)
    table.add_column("Endpoint", style="white", min_width=25)
    table.add_column("Method", style="cyan", justify="center", min_width=8)
    table.add_column("Status", justify="center", min_width=10)
    table.add_column("Response Time", justify="right", min_width=14)
    table.add_column("Errors", justify="center", min_width=8)

    for result in report.results:
        if result.status == TestStatus.PASSED:
            status_str = "[green]✅ PASSED[/green]"
        elif result.status == TestStatus.FAILED:
            status_str = "[red]❌ FAILED[/red]"
        elif result.status == TestStatus.ERROR:
            status_str = "[yellow]⚠️ ERROR[/yellow]"
        else:
            status_str = "[dim]⏭️ SKIPPED[/dim]"

        time_str = f"{result.response_time_ms:.0f}ms" if result.response_time_ms > 0 else "—"
        error_count = str(len(result.validation_errors)) if result.validation_errors else "0"

        table.add_row(
            result.endpoint.name,
            result.endpoint.method.value,
            status_str,
            time_str,
            error_count,
        )

    console.print(table)

    # Print failure details
    for result in report.results:
        if result.validation_errors:
            console.print(f"\n[red]❌ {result.endpoint.name}[/red] — {result.endpoint.method.value} {result.endpoint.url}")
            for err in result.validation_errors:
                console.print(f"   [{err.severity.value}] {err.message}")
                console.print(f"      Expected: {err.expected}")
                console.print(f"      Actual:   {err.actual}")
        if result.error_message:
            console.print(f"\n[yellow]⚠️ {result.endpoint.name}[/yellow] — {result.error_message}")

    # Summary panel
    console.print()
    summary_parts = []
    summary_parts.append(f"[bold]Total:[/bold] {report.total_endpoints}")
    summary_parts.append(f"[green]Passed:[/green] {report.passed}")
    summary_parts.append(f"[red]Failed:[/red] {report.failed}")
    summary_parts.append(f"[yellow]Errors:[/yellow] {report.errors}")
    summary_parts.append(f"[dim]Skipped:[/dim] {report.skipped}")
    summary_parts.append(f"[cyan]Time:[/cyan] {report.total_time_ms:.0f}ms")
    summary_parts.append(f"[bold]Success Rate:[/bold] {report.success_rate:.1f}%")

    border_color = "green" if report.all_passed else "red"
    console.print(Panel(
        " │ ".join(summary_parts),
        title="Summary",
        border_style=border_color,
    ))


@click.group()
@click.version_option(version=__version__, prog_name="apiwatch")
def main():
    """🔍 apiwatch — API Contract Testing & Health Monitor CLI.

    Continuously validate your APIs against YAML contracts.
    Detect breaking changes, performance degradation, and contract violations.
    """
    pass


@main.command()
@click.argument('contract_file', type=click.Path(exists=True))
@click.option('--format', '-f', 'output_format', type=click.Choice(['terminal', 'json', 'html', 'junit']), default='terminal', help='Output format')
@click.option('--output', '-o', 'output_file', type=click.Path(), default=None, help='Output file path')
@click.option('--tags', '-t', multiple=True, help='Filter endpoints by tags')
@click.option('--parallel/--sequential', default=True, help='Run tests in parallel or sequential')
@click.option('--max-concurrency', '-c', default=10, help='Max concurrent requests')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
@click.option('--quiet', '-q', is_flag=True, help='Only show summary')
def scan(contract_file, output_format, output_file, tags, parallel, max_concurrency, verbose, quiet):
    """Run API contract tests against live endpoints."""
    if not quiet:
        print_banner()

    tags_filter = list(tags) if tags else None

    try:
        runner = TestRunner(
            parallel=parallel,
            max_concurrency=max_concurrency,
            tags_filter=tags_filter,
        )

        if not quiet:
            console.print(f"📄 Loading contract: [cyan]{contract_file}[/cyan]")

        report = asyncio.run(runner.run_contract_file(contract_file))

        if output_format == 'terminal':
            if not quiet:
                print_summary(report)
            else:
                status = "✅ ALL PASSED" if report.all_passed else "❌ FAILURES DETECTED"
                console.print(f"{status} — {report.passed}/{report.total_endpoints} passed ({report.success_rate:.1f}%)")
        elif output_format == 'json':
            from .reporters.json_reporter import JsonReporter
            reporter = JsonReporter()
            output = reporter.generate(report)
            if output_file:
                Path(output_file).write_text(output)
                console.print(f"📁 JSON report saved to: [cyan]{output_file}[/cyan]")
            else:
                click.echo(output)
        elif output_format == 'html':
            from .reporters.html_reporter import HtmlReporter
            reporter = HtmlReporter()
            output = reporter.generate(report)
            dest = output_file or "apiwatch-report.html"
            Path(dest).write_text(output)
            console.print(f"📁 HTML report saved to: [cyan]{dest}[/cyan]")
        elif output_format == 'junit':
            from .reporters.junit_reporter import JunitReporter
            reporter = JunitReporter()
            output = reporter.generate(report)
            dest = output_file or "apiwatch-junit.xml"
            Path(dest).write_text(output)
            console.print(f"📁 JUnit report saved to: [cyan]{dest}[/cyan]")

        sys.exit(0 if report.all_passed else 1)

    except (RunnerError, ContractParseError) as e:
        console.print(f"[red]Error:[/red] {e}")
        sys.exit(2)
    except Exception as e:
        console.print(f"[red]Unexpected error:[/red] {e}")
        if verbose:
            console.print_exception()
        sys.exit(2)


@main.command()
@click.argument('contract_file', type=click.Path(exists=True))
def validate(contract_file):
    """Validate a contract YAML file without running tests."""
    print_banner()
    try:
        parser = ContractParser()
        config = parser.parse_file(contract_file)
        console.print(f"[green]✅ Contract is valid![/green]")
        console.print(f"   Name: {config.name}")
        console.print(f"   Base URL: {config.base_url}")
        console.print(f"   Endpoints: {len(config.endpoints)}")
        for ep in config.endpoints:
            status = "[green]●[/green]" if ep.enabled else "[dim]○[/dim]"
            console.print(f"   {status} {ep.method.value:7s} {ep.name}")
    except ContractParseError as e:
        console.print(f"[red]❌ Contract validation failed:[/red] {e}")
        sys.exit(1)


@main.command()
@click.argument('output_path', type=click.Path(), default='apiwatch-contract.yml')
def init(output_path):
    """Generate a sample contract YAML file."""
    sample = '''# apiwatch Contract File
# Docs: https://github.com/kennedyraju55/apiwatch

name: "My API Contract"
version: "1.0"
description: "API contract tests for my service"
base_url: "https://api.example.com"

# Variables (use ${var_name} in URLs/headers)
variables:
  api_version: "v1"

# Authentication (optional)
# auth:
#   type: bearer
#   token: $ENV{API_TOKEN}

# Default settings
default_timeout: 30
default_retries: 1

endpoints:
  - name: "Health Check"
    path: "/health"
    method: GET
    description: "Verify the API is healthy"
    tags: [health, smoke]
    expected:
      status_code: 200
      max_response_time_ms: 1000
      body_contains: ["ok"]

  - name: "List Users"
    path: "/${api_version}/users"
    method: GET
    description: "List all users"
    tags: [users, crud]
    expected:
      status_code: 200
      content_type: "application/json"
      max_response_time_ms: 3000
      json_schema:
        type: object
        required: [data]
        properties:
          data:
            type: array

  - name: "Create User"
    path: "/${api_version}/users"
    method: POST
    body:
      name: "Test User"
      email: "test@example.com"
    headers:
      Content-Type: "application/json"
    tags: [users, crud, write]
    expected:
      status_code: 201
      content_type: "application/json"
      max_response_time_ms: 5000
'''
    Path(output_path).write_text(sample)
    console.print(f"[green]✅ Sample contract created:[/green] {output_path}")
    console.print("Edit it with your API endpoints, then run:")
    console.print(f"  [cyan]apiwatch scan {output_path}[/cyan]")


if __name__ == "__main__":
    main()
