"""
Core CRUD operations: add, delete, list, info, open.
"""

from __future__ import annotations

import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from .exceptions import (
    FileNotFoundSmError,
    ScriptAlreadyExistsError,
    VersionNotFoundError
)
from .logger import log
from .models import ScriptEntry, VersionEntry
from .paths import VERSION_HISTORY_STORAGE
from .registry import delete_entry, get_entry, get_script_names, load_registry, save_entry
from .todo import manage_todo
from .ui import (
    console,
    print_error,
    print_info,
    print_script_info_header,
    print_success,
    print_version_history_table,
    print_warning
)
from .version_control import _add_notes_header, _sha256


# list
def list_scripts() -> None:
    names = get_script_names()
    if not names:
        print_warning("No scripts are currently under management.")
        return
    for name in names:
        entry = get_entry(name)
        tag = "[dim](modular)[/dim]" if entry.project_type == "modular" else ""
        console.print(f"[bold magenta]{name}[/bold magenta] {tag}")


# add
def add_script(
    script_name: str,
    script_path: str,
    current_version: str,
    notes: str,
    todo: list[str],
    alias: list[str],
    project_type: str
) -> None:
    registry = load_registry()
    if script_name in registry:
        raise ScriptAlreadyExistsError(f"'{script_name}' is already under management.")

    path = Path(script_path)
    if not path.exists():
        raise FileNotFoundSmError(f"No file at '{script_path}'.")

    if project_type == "script":
        # Create dedicated version-history folder
        vhf = VERSION_HISTORY_STORAGE / path.stem
        vhf.mkdir(exist_ok=True)

        # Save initial snapshot
        content = path.read_text()
        content_hash = _sha256(content)
        snapshot_name = f"{path.stem}_v.{current_version}"
        snapshot_path = vhf / snapshot_name
        snapshot_path.write_text(_add_notes_header(content, "The first snapshot of the script"))

        initial_version = VersionEntry(
            version=   current_version,
            filename=  snapshot_name,
            notes=     "The first snapshot of the script",
            timestamp= datetime.now().isoformat(),
            sha256=    content_hash,
        )

        entry = ScriptEntry(
            alias=                  alias,
            path=                   script_path,
            notes=                  notes,
            todo=                   todo,
            project_type=           "script",
            version_history_folder= str(vhf),
            version_history=        [initial_version],
            current_version=        current_version,
        )
    else:
        entry = ScriptEntry(
            alias=        alias,
            path=         script_path,
            notes=        notes,
            todo=         todo,
            project_type= "modular",
        )

    save_entry(script_name, entry)
    print_success(f"'{script_name}' added to management as a {project_type} project.")
    log("add", f"Added '{script_name}' ({project_type}) at {script_path}")

# del
def delete_script(
    script_name: str,
    keep_version_history: bool,
    rm_script: bool
) -> None:
    entry = get_entry(script_name)

    if entry.project_type == "script" and not keep_version_history:
        vhf = entry.version_history_folder_obj
        if vhf.exists():
            shutil.rmtree(vhf)

    if rm_script:
        sp = entry.path_obj
        if sp.exists():
            sp.unlink()

    delete_entry(script_name)
    console.print(f"[bold red]'{script_name}' removed from management.[/bold red]")
    log("del", f"Deleted '{script_name}' (keep_vh={keep_version_history}, rm_script={rm_script})")

# version-history
def view_version_history(script_name: str) -> None:
    entry = get_entry(script_name)
    if entry.project_type != "script":
        print_warning(f"'{script_name}' is a modular project – version history is not tracked.")
        return
    print_version_history_table(
        script_name,
        entry.version_history,
        entry.current_version,
        entry.version_history_folder
    )

# info
def view_script_info(script_name: str) -> None:
    if script_name == "all":
        names = get_script_names()
        for i, name in enumerate(names):
            print_script_info_header(name)
            view_script_info(name)
            if i < len(names) - 1:
                console.print()
        return

    entry = get_entry(script_name)

    console.print(f"[bold white]Project type:[/bold white] [bold cyan]{entry.project_type}[/bold cyan]")
    console.print(
        f"[bold white]Aliases:[/bold white] [bold yellow]{', '.join(entry.alias) or '(none)'}[/bold yellow]")
    console.print(f"[bold white]Path:[/bold white] [bold green]{entry.path}[/bold green]")

    if entry.project_type == "script":
        view_version_history(script_name)

    console.print(f"[bold white]Notes:[/bold white] [bold chartreuse3]{entry.notes}[/bold chartreuse3]")
    console.print("[bold white]To-do list:[/bold white]")
    manage_todo(script_name, [], [])


# open
def open_file(script_name: str, view_file: bool, version: str | None) -> None:
    entry = get_entry(script_name)

    if entry.project_type == "modular": view_file = True

    if version is None:
        path = str(entry.path_obj) if view_file else str(entry.path_obj.parent)
        subprocess.Popen(
            ["code", path],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True
        )
        print_info(f"Opened in VSCode: {path}")
        log("open", f"{script_name}: opened {path}")
        return

    # Open a specific version file (scripts only)
    if entry.project_type != "script":
        print_error("Version files are only available for single-script projects.")
        return

    versions = [vh.version for vh in entry.version_history]
    if version not in versions:
        raise VersionNotFoundError(f"Version '{version}' not found for '{script_name}'.")

    ver_path = str(entry.version_history_folder_obj / f"{entry.path_obj.stem}_v.{version}")
    subprocess.Popen(
        ["gedit", ver_path],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True
    )
    print_info(f"Opened version {version} in gedit: {ver_path}")
    log("open", f"{script_name}: opened version {version} in gedit")