#!/usr/bin/env python3
"""
Script Manager (sm) – CLI entry point.

Usage examples
──────────────
  sm list
  sm add my-script /path/to/script.py --type script
  sm add my-project /path/to/project/ --type modular
  sm del my-script
  sm todo                          # all scripts
  sm todo -n my-script -a "write tests"
  sm save my-script -u minor -n "Added feature X"
  sm restore my-script 1.2.0 --save-current
  sm compare my-script 1.1.0
  sm version-history my-script
  sm info my-script
  sm info all
  sm open my-script
  sm edit my-script --alias
"""

from __future__ import annotations

import argparse
import sys

from edit_registry import handle_edit
from exceptions import SmError, VersionControlUnsupportedError
from operations import (
    add_script,
    delete_script,
    list_scripts,
    open_file,
    view_script_info,
    view_version_history
)
from searching import match_query
from todo import manage_todo
from ui import console, print_error
from version_control import compare, restore, save

# CLI argument parser
def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sm", description="Script Manager – manage, version-control, and annotate your scripts.")

    sub = parser.add_subparsers(dest="command")

    # list
    sub.add_parser("list", help="List all managed scripts/projects.")

    # add
    p_add = sub.add_parser("add", help="Add a script or modular project.")

    p_add.add_argument("name",  help="Name to register.")
    p_add.add_argument("path",  help="Absolute path to the script or project root.")
    p_add.add_argument("--type", "-t",   dest="project_type", choices=["script", "modular"], default="script", help="Project type (default: script).")
    p_add.add_argument("--alias",   "-a",  default=[], nargs="+", help="Alias(es).")
    p_add.add_argument("--version", "-v",  default="1.0.0", help="Initial version (scripts only).")
    p_add.add_argument("--notes",   "-n",  default="", nargs="+", help="Notes about the script.")
    p_add.add_argument("--todo",    "-td", default=[], nargs="+", help="Initial to-do items.")

    # del
    p_del = sub.add_parser("del", help="Remove a script/project from management.")

    p_del.add_argument("name")
    p_del.add_argument("--keep-version-history", "-k",  action="store_true", help="Keep the stored version files on disk.")
    p_del.add_argument("--rm-script", "-rm", action="store_true", help="Also delete the original script file.")

    # todo
    p_todo = sub.add_parser("todo", help="Manage to-do lists.")

    p_todo.add_argument("--name",   "-n",  default=None,    help="Script name (omit for all).")
    p_todo.add_argument("--add",    "-a",  default=[], nargs="+", help="Items to add.")
    p_todo.add_argument("--remove", "-rm", default=[], type=int, nargs="+", help="1-based index(es) to remove.")

    # save
    p_save = sub.add_parser("save", help="Snapshot the current script (scripts only).")

    p_save.add_argument("name")
    p_save.add_argument("--update", "-u", choices=["major", "minor", "patch"], default="patch", help="SemVer bump type.")
    p_save.add_argument("--notes",  "-n",  default="", nargs="+")
    p_save.add_argument("--latest", "-l",  action="store_true", help="Overwrite the last version file instead of creating a new one.")
    p_save.add_argument("--update-timestamp", "-ut", action="store_true", help="Refresh the timestamp when using --latest.")

    # restore
    p_restore = sub.add_parser("restore", help="Restore a saved version (scripts only).")

    p_restore.add_argument("name")
    p_restore.add_argument("version", help="Version to restore, e.g. 1.2.3")
    p_restore.add_argument("--save-current", action="store_true", help="Auto-save the current content before restoring.")

    # compare
    p_compare = sub.add_parser("compare", help="Diff the live script against a version (scripts only).")

    p_compare.add_argument("name")
    p_compare.add_argument("version")

    # version-history
    p_vh = sub.add_parser("version-history", help="Show version history (scripts only).")

    p_vh.add_argument("name")

    # ── info ────────────────────────────────────────────────────────────────
    p_info = sub.add_parser("info", help="Show full registry info for a script/project.")

    p_info.add_argument("name", help="Script name or 'all'.")

    # open
    p_open = sub.add_parser("open", help="Open a script/project in an editor.")

    p_open.add_argument("name")
    p_open.add_argument("--file",    "-f", action="store_true", help="Open the exact file instead of its parent directory.")
    p_open.add_argument("--version", "-v", default=None, help="Open a specific version file (scripts only).")

    # edit
    p_edit = sub.add_parser("edit", help="Interactively edit registry fields.")

    p_edit.add_argument("name")
    p_edit.add_argument("--script-name",      "-sn",  action="store_true")
    p_edit.add_argument("--alias",            "-a",   action="store_true")
    p_edit.add_argument("--path",             "-p",   action="store_true")
    p_edit.add_argument("--ver-his-folder",   "-vhf", action="store_true")
    p_edit.add_argument("--version-history",  "-v",   action="store_true")
    p_edit.add_argument("--curr-version",     "-c",   action="store_true")
    p_edit.add_argument("--notes",            "-n",   action="store_true")
    p_edit.add_argument("--todo",             "-t",   action="store_true")
    p_edit.add_argument("--project-type",     "-pt",  action="store_true")

    return parser

# Main function
def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    console.print()  # Leading blank line

    if args.command is None:
        parser.print_help()
        console.print()
        return

    # Resolve script name through searching
    try:
        name_attr = getattr(args, "name", None)
        if (name_attr is not None and name_attr != "all" and args.command != "add"):
            # todo uses --name (optional)
            if args.command == "todo" and args.name is None:
                pass
            else:
                args.name = match_query(args.name)
    except SmError as exc:
        print_error(str(exc))
        console.print()
        sys.exit(2)

    # Dispatch
    try:
        if args.command == "list":
            list_scripts()

        elif args.command == "add":
            add_script(
                args.name,
                args.path,
                args.version,
                " ".join(args.notes) if isinstance(args.notes, list) else args.notes,
                args.todo,
                args.alias,
                args.project_type
            )

        elif args.command == "del":
            delete_script(args.name, args.keep_version_history, args.rm_script)

        elif args.command == "todo":
            manage_todo(args.name, args.add, args.remove)

        elif args.command == "save":
            save(
                args.name,
                args.update,
                " ".join(args.notes) if isinstance(args.notes, list) else args.notes,
                args.latest,
                args.update_timestamp
            )

        elif args.command == "restore":
            restore(args.name, args.version, args.save_current)

        elif args.command == "compare":
            compare(args.name, args.version)

        elif args.command == "version-history":
            view_version_history(args.name)

        elif args.command == "info":
            view_script_info(args.name)

        elif args.command == "open":
            open_file(args.name, args.file, args.version)

        elif args.command == "edit":
            handle_edit(
                args.name,
                args.script_name,
                args.alias,
                args.path,
                args.ver_his_folder,
                args.version_history,
                args.curr_version,
                args.notes,
                args.todo,
                args.project_type
            )

    except VersionControlUnsupportedError as exc:
        print_error(str(exc))
    except SmError as exc:
        print_error(str(exc))
        sys.exit(2)
    except KeyboardInterrupt:
        console.print("\nAborted.", style="bold yellow")

    console.print()  # Trailing blank line

if __name__ == "__main__":
    main()