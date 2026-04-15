from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich import box
from src.classifier import CONFIG_ERROR, NETWORK_ERROR, DEPENDENCY_READINESS, UNKNOWN

console = Console()

# Colors for each failure class
FAILURE_COLORS = {
    CONFIG_ERROR: "yellow",
    NETWORK_ERROR: "red",
    DEPENDENCY_READINESS: "orange3",
    UNKNOWN: "grey70",
}

# Icons for each failure class
FAILURE_ICONS = {
    CONFIG_ERROR: "⚙️",
    NETWORK_ERROR: "🌐",
    DEPENDENCY_READINESS: "⏳",
    UNKNOWN: "❓",
}


def print_header(project_name):
    """Print the report header"""
    console.print()
    console.print(Panel(
        f"[bold cyan]🔍 Docker Failure Triage Report[/bold cyan]\n"
        f"[white]Project: [bold]{project_name}[/bold][/white]",
        box=box.DOUBLE,
        border_style="cyan"
    ))
    console.print()


def print_healthy(container_name):
    """Print healthy container status"""
    console.print(Panel(
        f"[bold green]✅ {container_name}[/bold green]\n"
        f"[green]Container is running normally. No issues found.[/green]",
        border_style="green"
    ))
    console.print()


def print_container_report(rec):
    """Print full report for one container"""
    container = rec.get("container", "unknown")
    failure_class = rec.get("failure_class")
    confidence = rec.get("confidence", "LOW")
    exit_code = rec.get("exit_code", 0)
    restart_count = rec.get("restart_count", 0)
    evidence = rec.get("evidence", [])
    top_causes = rec.get("top_causes", [])
    fix_steps = rec.get("fix_steps", [])
    example_fix = rec.get("example_fix", "")

    # Check if healthy
    if rec.get("status") == "healthy":
        print_healthy(container)
        return

    color = FAILURE_COLORS.get(failure_class, "grey70")
    icon = FAILURE_ICONS.get(failure_class, "❓")

    # Container header
    console.print(Panel(
        f"[bold red]🚨 Container: {container}[/bold red]\n"
        f"[white]Status: [yellow]restarting/exited[/yellow]   "
        f"Exit Code: [red]{exit_code}[/red]   "
        f"Restarts: [red]{restart_count}[/red][/white]",
        border_style="red"
    ))
    console.print()

    # Failure class
    console.print(
        f"  {icon}  [bold {color}]Failure Class: {failure_class}[/bold {color}]"
        f"   [white]Confidence: [bold]{confidence}[/bold][/white]"
    )
    console.print()

    # Evidence lines
    if evidence:
        console.print("  [bold magenta]📋 Evidence from logs:[/bold magenta]")
        for line in evidence:
            console.print(f"     [magenta]→ {line}[/magenta]")
        console.print()

    # Top causes
    if top_causes:
        console.print("  [bold yellow]💡 Top Likely Causes:[/bold yellow]")
        for i, cause in enumerate(top_causes, 1):
            console.print(f"     [yellow]{i}. {cause}[/yellow]")
        console.print()

    # Fix steps
    if fix_steps:
        console.print("  [bold green]🛠  Fix Steps:[/bold green]")
        for i, step in enumerate(fix_steps, 1):
            console.print(f"     [green]{i}. {step}[/green]")
        console.print()

    # Example fix
    if example_fix:
        console.print("  [bold cyan]📝 Example Fix:[/bold cyan]")
        console.print(Panel(
            f"[cyan]{example_fix.strip()}[/cyan]",
            border_style="cyan",
            padding=(1, 2)
        ))
    console.print()


def print_summary_table(recommendations):
    """Print a summary table of all containers"""
    table = Table(
        title="📊 Summary",
        box=box.ROUNDED,
        border_style="cyan",
        show_lines=True
    )

    table.add_column("Container", style="white", no_wrap=True)
    table.add_column("Failure Class", style="bold")
    table.add_column("Confidence", justify="center")
    table.add_column("Exit Code", justify="center")
    table.add_column("Restarts", justify="center")

    for rec in recommendations:
        container = rec.get("container", "unknown")
        failure_class = rec.get("failure_class") or "HEALTHY"
        confidence = rec.get("confidence") or "—"
        exit_code = str(rec.get("exit_code", 0))
        restart_count = str(rec.get("restart_count", 0))

        color = FAILURE_COLORS.get(failure_class, "green")

        table.add_row(
            container,
            f"[{color}]{failure_class}[/{color}]",
            confidence,
            exit_code,
            restart_count
        )

    console.print(table)
    console.print()


def print_report(project_name, recommendations):
    """Main function - prints the full triage report"""
    print_header(project_name)
    print_summary_table(recommendations)

    for rec in recommendations:
        print_container_report(rec)

    console.print(Panel(
        "[bold green]✅ Triage Complete![/bold green]\n"
        "[white]Fix the issues above and run [bold]docker compose up[/bold] again.[/white]",
        border_style="green"
    ))