"""
To-do list management for registered scripts and modular projects.
"""

from __future__ import annotations

from .logger import log
from .registry import get_entry, get_script_names, save_entry
from .ui import console, print_success, print_todo

def manage_todo(script_name: str | None, add_list: list[str], rm_indices: list[int]) -> None:
    """
    View and modify to-do lists.

    Behaviour matrix
    ────────────────
    script_name=None, add=[], rm=[]   → print all scripts' todo lists
    script_name=X,    add=[], rm=[]   → print X's todo list
    script_name=X,    add=[…]         → append items
    script_name=X,    rm=[…]          → remove by 1-based index
    script_name=X,    add=[…], rm=[…] → remove then append
    """

    if script_name is None:
        for name in get_script_names():
            entry = get_entry(name)
            print_todo(name, entry.todo)
        return

    entry = get_entry(script_name)

    # View only
    if not add_list and not rm_indices:
        print_todo(script_name, entry.todo)
        return

    todo = list(entry.todo)  # copy

    # Remove (1-based indices, applied before add so indices stay stable)
    if rm_indices:
        todo = [item for idx, item in enumerate(todo, 1) if idx not in rm_indices]

    # Add
    if add_list:
        todo.extend(add_list)

    entry.todo = todo
    save_entry(script_name, entry)

    print_success(f"TODO list updated for '{script_name}'.")
    log("todo", f"{script_name}: todo list updated")
    print_todo(script_name, todo)