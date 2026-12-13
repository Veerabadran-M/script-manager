"""
UI layer – all Rich-based rendering lives here.
The rest of the codebase imports `console` from this module
and calls the helper functions below rather than formatting Rich markup inline.
"""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich.text import Text

# Shared console instance used by every module
console = Console()

# Display helpers

def print_todo(name: str, todo_list: list[str]) -> None:
    """Render a To-do list inside a coloured panel."""
    if not todo_list:
        console.print(f"No To-do items for [bold magenta]{name}[/bold magenta].", style="bold red")
        return

    text = Text()
    for idx, item in enumerate(todo_list):
        text.append(f"{idx + 1}. ", style="bold blue")
        suffix = "\n" if idx < len(todo_list) - 1 else ""
        text.append(f"{item}{suffix}", style="bold hot_pink")

    console.print(
        Panel(
            text,
            title=f"[bold blue]{name}[/bold blue]",
            border_style="cyan"
        )
    )

def print_version_history_table(
    script_name: str,
    version_history: list,
    current_version: str,
    version_history_folder: str,
) -> None:
    """Print a Rich table of version history rows."""
    table = Table(
        title=f"Version History – {script_name}",
        title_style="bold magenta",
        border_style="blue",
        header_style="bold magenta"
    )
    table.add_column("Version",   justify="center")
    table.add_column("File",      justify="center")
    table.add_column("Notes",     justify="center")
    table.add_column("Timestamp", justify="center")
    table.add_column("SHA-256",   justify="center")

    for entry in version_history:
        sha_short = entry.sha256[:12] + "…" if entry.sha256 else "—"
        table.add_row(
            entry.version,
            entry.filename,
            entry.notes,
            entry.timestamp,
            sha_short
        )

    console.print(f"[bold white]Version History Folder:[/bold white] [bold blue]{version_history_folder}[/bold blue]")
    console.print(table)
    console.print(f"[bold white]Current version:[/bold white] [bold yellow]{current_version}[/bold yellow]")

def print_script_info_header(script_name: str) -> None:
    """Print a decorative section divider for a script."""
    console.print(
        Rule(
            f"[bold sky_blue1]{script_name}[/bold sky_blue1]",
            style="bold sky_blue1",
            characters="="
        )
    )

def print_success(message: str) -> None:
    console.print(message, style="bold green")

def print_warning(message: str) -> None:
    console.print(message, style="bold yellow")

def print_error(message: str) -> None:
    console.print(message, style="bold red")

def print_info(message: str) -> None:
    console.print(message, style="bold white")