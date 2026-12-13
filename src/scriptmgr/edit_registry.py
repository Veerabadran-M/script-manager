"""
Interactive registry editor.
Each flag passed via `sm edit` routes to one focused sub-handler.
"""

from __future__ import annotations

import re
import shutil
from datetime import datetime
from pathlib import Path

from rich.prompt import Prompt
from rich.table import Table

from .exceptions import InvalidInputError, InvalidVersionFormatError
from .logger import log
from .models import VersionEntry
from .registry import get_entry, rename_entry, save_entry
from .ui import console, print_error, print_success, print_warning

SEMVER_PATTERN = r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$"

# Route to appropriate function based on input flag
def handle_edit(
    script_name: str,
    edit_script_name: bool,
    edit_alias: bool,
    edit_path: bool,
    edit_vhf: bool,
    edit_version_history: bool,
    edit_curr_version: bool,
    edit_notes: bool,
    edit_todo: bool,
    edit_project_type: bool
) -> None:

    if edit_script_name:
        _edit_name(script_name)
    elif edit_alias:
        _edit_alias(script_name)
    elif edit_path:
        _edit_path(script_name)
    elif edit_vhf:
        _edit_vhf(script_name)
    elif edit_version_history:
        _edit_version_history(script_name)
    elif edit_curr_version:
        _edit_curr_version(script_name)
    elif edit_notes:
        _edit_notes(script_name)
    elif edit_todo:
        console.print("Use the [bold]todo[/bold] command to manage the to-do list.", style="bold blue")
    elif edit_project_type:
        _edit_project_type(script_name)
    else:
        print_warning("No edit flag provided. Use --help to see available options.")


# Edit script name
def _edit_name(script_name: str) -> None:
    console.print(f"Current name: [bold blue]{script_name}[/bold blue]")
    new_name = Prompt.ask("Enter new script name").strip()
    if not new_name:
        print_error("Name cannot be empty.")
        return
    rename_entry(script_name, new_name)
    print_success(f"Renamed '{script_name}' → '{new_name}'.")
    log("edit", f"Renamed '{script_name}' → '{new_name}'")

# Edit alias(es)
def _edit_alias(script_name: str) -> None:
    entry = get_entry(script_name)
    aliases = list(entry.alias)

    console.print(f"Current aliases: [bold blue]{', '.join(aliases) or '(none)'}[/bold blue]")
    choice = Prompt.ask("Add or delete alias? (a/d)").strip().lower()

    if choice == "a":
        raw = Prompt.ask("Enter alias(es) – separate multiple with ','")
        new_aliases = [a.strip() for a in raw.split(",") if a.strip()]
        aliases.extend(new_aliases)
        entry.alias = aliases
        save_entry(script_name, entry)
        print_success(f"Aliases updated: {', '.join(aliases)}")
        log("edit", f"{script_name}: aliases updated")

    elif choice == "d":
        for idx, alias in enumerate(aliases, 1):
            console.print(f"  {idx}) {alias}")
        raw = Prompt.ask("Enter index(es) to remove – separate with spaces")
        try:
            rm_set = {int(i) for i in raw.split()}
        except ValueError:
            raise InvalidInputError("Indices must be integers.")
        entry.alias = [a for i, a in enumerate(aliases, 1) if i not in rm_set]
        save_entry(script_name, entry)
        print_success(f"Aliases updated: {', '.join(entry.alias)}")
        log("edit", f"{script_name}: aliases updated")
    else:
        print_error("Invalid choice – expected 'a' or 'd'.")

# Edit entry-point path
def _edit_path(script_name: str) -> None:
    entry = get_entry(script_name)
    console.print(f"Current path: [bold blue]{entry.path}[/bold blue]")
    new_path = Prompt.ask("Enter new script path").strip()
    p = Path(new_path)
    if not p.exists():
        print_error("Path does not exist.")
        return
    if entry.project_type == "script" and not p.is_file():
        print_error("Path is not a file.")
        return
    elif entry.project_type == "modular" and not p.is_dir():
        print_error("Path is not a folder.")
        return
    entry.path = new_path
    save_entry(script_name, entry)
    print_success(f"Path updated to: {new_path}")
    log("edit", f"{script_name}: path updated to {new_path}")

# Edit version history folder path
def _edit_vhf(script_name: str) -> None:
    entry = get_entry(script_name)
    if entry.project_type != "script":
        print_error("Version history folder only applies to single-script projects.")
        return
    console.print(f"Current version history folder: [bold blue]{entry.version_history_folder}[/bold blue]")
    new_vhf = Prompt.ask("Enter new version history folder path").strip()
    p = Path(new_vhf)
    if not p.exists():
        print_error("Path does not exist.")
        return
    if not p.is_dir():
        print_error("Path is not a directory.")
        return
    entry.version_history_folder = new_vhf
    save_entry(script_name, entry)
    print_success(f"Version history folder updated to: {new_vhf}")
    log("edit", f"{script_name}: version history folder updated")

# Edit version history
def _edit_version_history(script_name: str) -> None:
    entry = get_entry(script_name)
    if entry.project_type != "script":
        print_error("Version history only applies to single-script projects.")
        return
    vh = entry.version_history
    _print_vh_table(vh)
    choice = Prompt.ask("Action – Edit notes / Delete / Add (e/d/a)").strip().lower()

    if choice == "e":
        idx = _ask_index(len(vh))
        row = vh[idx]
        console.print(f"Current notes: [bold blue]{row.notes}[/bold blue]")
        row.notes = Prompt.ask("New notes")
        save_entry(script_name, entry)
        print_success("Notes updated.")
        log("edit", f"{script_name}: version history notes updated (v{row.version})")

    elif choice == "d":
        idx = _ask_index(len(vh))
        target = vh[idx]
        if target.version == entry.current_version:
            print_error("Cannot delete the current version entry.")
            return
        removed = vh.pop(idx)
        save_entry(script_name, entry)
        print_success(f"Removed version {removed.version}.")
        log("edit", f"{script_name}: removed version history entry v{removed.version}")

    elif choice == "a":
        version = Prompt.ask("Version (SemVer x.y.z)").strip()
        if not re.fullmatch(SEMVER_PATTERN, version):
            raise InvalidVersionFormatError(f"Invalid SemVer: '{version}'")
        if any(v.version == version for v in vh):
            print_error(f"Version {version} already exists.")
            return
        filename  = Prompt.ask("Filename")
        notes     = Prompt.ask("Notes")
        ts_raw    = Prompt.ask("Timestamp (blank = now)", default="").strip()
        timestamp = ts_raw or datetime.now().isoformat()
        vh.append(VersionEntry(version, filename, notes, timestamp))
        save_entry(script_name, entry)
        print_success("Version entry added.")
        log("edit", f"{script_name}: added version history entry v{version}")

    else:
        print_error("Invalid choice.")

# Editt current version
def _edit_curr_version(script_name: str) -> None:
    entry = get_entry(script_name)
    if entry.project_type != "script":
        print_error("Current version only applies to single-script projects.")
        return
    console.print(f"Current version: [bold blue]{entry.current_version}[/bold blue]")
    new_ver = Prompt.ask("Enter new current version").strip()
    entry.current_version = new_ver
    save_entry(script_name, entry)
    print_success(f"Current version updated to: {new_ver}")
    log("edit", f"{script_name}: current_version updated to {new_ver}")

# Edit notes
def _edit_notes(script_name: str) -> None:
    entry = get_entry(script_name)
    console.print(f"Current notes:\n[bold blue]{entry.notes}[/bold blue]")
    new_notes = Prompt.ask("Enter new notes")
    entry.notes = new_notes
    save_entry(script_name, entry)
    print_success("Notes updated.")
    log("edit", f"{script_name}: notes updated")

# Edit project type
def _edit_project_type(script_name: str) -> None:
    entry = get_entry(script_name)
    console.print(f"Current project type: [bold blue]{entry.project_type}[/bold blue]")
    new_type = Prompt.ask("New project type (script/modular)").strip().lower()
    if new_type not in ("script", "modular"):
        print_error("Invalid project type. Choose 'script' or 'modular'.")
        return
    entry.project_type = new_type
    save_entry(script_name, entry)
    print_success(f"Project type updated to: {new_type}\n")
    log("edit", f"{script_name}: project_type updated to {new_type}")
    _edit_path(script_name)

    choice = Prompt.ask("\nKeep the version history of the script? (y/n)").strip().lower()

    if choice == "y":
        return

    elif choice == "n":
        rm_choice = Prompt.ask("Delete version files from disk too? (y/n)").strip().lower()

        if rm_choice == "y":
            vhf = entry.version_history_folder_obj
            if vhf.exists() and vhf.is_dir():
                shutil.rmtree(vhf)
                print_success(f"Deleted version history folder: {vhf}")
            else:
                print_warning("Version history folder not found on disk — skipping.")

        # Re-fetch entry to automatically remove version control related fields since the project type is changed
        entry = get_entry(script_name)
        save_entry(script_name, entry)
        print_success("Version history cleared from registry.")
        log("edit", f"{script_name}: version history {'deleted from disk and ' if rm_choice == 'y' else ''} cleared from registry during script→modular conversion")
        
# Print version history data
def _print_vh_table(vh: list[VersionEntry]) -> None:
    table = Table(
        title="Version History",
        title_style="bold magenta",
        border_style="blue",
        header_style="bold magenta",
    )
    table.add_column("#",         justify="center")
    table.add_column("Version",   justify="center")
    table.add_column("Filename",  justify="center")
    table.add_column("Notes",     justify="center")
    table.add_column("Timestamp", justify="center")
    table.add_column("SHA-256",   justify="center")

    for idx, row in enumerate(vh, 1):
        sha_short = row.sha256[:12] + "…" if row.sha256 else "—"
        table.add_row(str(idx), row.version, row.filename, row.notes, row.timestamp, sha_short)

    console.print(table)

# Ask user 1-based index
def _ask_index(max_len: int) -> int:
    raw = Prompt.ask(f"Enter index (1–{max_len})").strip()
    try:
        idx = int(raw)
    except ValueError:
        raise InvalidInputError("Index must be an integer.")
    if idx < 1 or idx > max_len:
        raise InvalidInputError(f"Index {idx} is out of range (1–{max_len}).")
    return idx - 1