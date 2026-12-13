"""
Version-control operations: save, restore, compare.
These commands are only available for project_type == "script".
Modular projects will get a VersionControlUnsupportedError.
"""

from __future__ import annotations

import difflib
import hashlib
import re
from datetime import datetime
from pathlib import Path

from .exceptions import (
    FileNotFoundSmError,
    InvalidVersionFormatError,
    VersionControlUnsupportedError,
    VersionNotFoundError
)
from .logger import log
from .models import ScriptEntry, VersionEntry
from .registry import get_entry, save_entry
from .ui import console, print_error, print_success, print_warning

SEMVER_PATTERN = r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$"

# Returns SHA256 hash of a content
def _sha256(content: str) -> str:
    return hashlib.sha256(content.encode()).hexdigest()

# Validates SemVer format
def _validate_semver(version: str) -> None:
    if not re.fullmatch(SEMVER_PATTERN, version):
        raise InvalidVersionFormatError(f"Invalid SemVer format: '{version}'")

# Update SemVer version
def _update_semver(old: str, update_type: str) -> str:
    _validate_semver(old)
    major, minor, patch = map(int, old.split("."))
    if update_type == "major": major += 1; minor = 0; patch = 0
    elif update_type == "minor": minor += 1; patch = 0
    elif update_type == "patch": patch += 1
    return f"{major}.{minor}.{patch}"

# Add notes header to content
def _add_notes_header(content: str, notes: str) -> str:
    return f"#>Notes: {notes}\n{content}"

# Remove notes header from content
def _remove_notes_header(content: str) -> str:
    if content.startswith("#>Notes:"):
        return "\n".join(content.split("\n")[1:])
    return content

# Checks type of project
def _require_script(entry: ScriptEntry, cmd: str) -> None:
    if entry.project_type != "script":
        raise VersionControlUnsupportedError(f"'{cmd}' is only available for single-script projects, not modular ones.")

def _version_path(entry: ScriptEntry, version: str) -> Path:
    stem = entry.path_obj.stem
    return entry.version_history_folder_obj / f"{stem}_v.{version}"

# save
def save(
    script_name: str,
    update_type: str,
    notes: str,
    latest: bool,
    update_timestamp: bool
) -> None:
    """
    Snapshot the current script content.

    *   Deduplicates by SHA-256 – if an identical snapshot already exists
        it exits early (O(1) per stored version).
    *   ``--latest`` overwrites the last version file in place.
    *   Otherwise updates the SemVer and appends a new history entry.
    """
    entry = get_entry(script_name)
    _require_script(entry, "save")

    script_path = entry.path_obj
    if not script_path.exists():
        raise FileNotFoundSmError(f"Script file not found: {script_path}")

    current_content = script_path.read_text()
    current_hash    = _sha256(current_content)

    # O(1) duplicate detection via stored SHA-256 hashes
    for vh in entry.version_history:
        if vh.sha256 == current_hash:
            console.print(f"Identical content already saved at version [blue]{vh.version}[/blue]", style="bold")
            log("save", f"{script_name}: duplicate content, skipped (v{vh.version})")
            return

    # ── --latest: overwrite last version file ──────────────────────────────
    if latest:
        last = entry.version_history[-1]
        last_path = entry.version_history_folder_obj / last.filename

        # Preserve existing notes header if caller supplied none
        if notes:
            new_content = _add_notes_header(current_content, notes)
            last.notes  = notes
        else:
            header_line = last_path.read_text().splitlines()[0]
            new_content = header_line + "\n" + current_content

        last_path.write_text(new_content)
        last.sha256 = current_hash

        if update_timestamp:
            last.timestamp = datetime.now().isoformat()

        save_entry(script_name, entry)
        console.print(f"Overwrote latest version file [blue]{last.version}[/blue]", style="bold")
        log("save", f"{script_name}: overwrote latest (v{last.version})")
        return

    # New version
    new_version  = _update_semver(entry.current_version, update_type)
    new_filename = f"{entry.path_obj.stem}_v.{new_version}"
    new_path     = entry.version_history_folder_obj / new_filename

    new_path.write_text(_add_notes_header(current_content, notes))

    new_entry = VersionEntry(
        version=   new_version,
        filename=  new_filename,
        notes=     notes,
        timestamp= datetime.now().isoformat(),
        sha256=    current_hash
    )
    entry.version_history.append(new_entry)
    entry.current_version = new_version

    save_entry(script_name, entry)
    print_success(f"Saved {script_name} as version {new_version} → {new_path}")
    log("save", f"{script_name}: new version {new_version} saved")

# restore
def restore(script_name: str, version: str, save_current: bool) -> None:
    """Restore *script_name* to a previously saved *version*."""
    entry = get_entry(script_name)
    _require_script(entry, "restore")

    versions = [vh.version for vh in entry.version_history]
    if version not in versions:
        raise VersionNotFoundError(f"Version '{version}' not found in history for '{script_name}'.")

    ver_path = _version_path(entry, version)

    # Save current before restoring if requested
    if save_current:
        save(script_name, "patch", f"Auto-save before restoring {version}", False, False)

    restored_content = _remove_notes_header(ver_path.read_text())

    # Guard: skip if already identical
    if entry.path_obj.read_text() == restored_content:
        print_warning("Current content is already identical to the requested version.")
        return

    entry.path_obj.write_text(restored_content)
    print_success(f"Restored '{script_name}' to version {version}.")
    log("restore", f"{script_name}: restored to v{version}")

# compare
def compare(script_name: str, version: str) -> None:
    """Show a unified diff between the live script and a stored version."""
    entry = get_entry(script_name)
    _require_script(entry, "compare")

    script_path = entry.path_obj
    ver_path    = _version_path(entry, version)

    if not script_path.exists():
        raise FileNotFoundSmError(f"Script not found: {script_path}")
    if not ver_path.exists():
        raise FileNotFoundSmError(f"Version file not found: {ver_path}")

    current  = script_path.read_text()
    historic = _remove_notes_header(ver_path.read_text())

    diff = list(difflib.unified_diff(
        current.splitlines(keepends=True),
        historic.splitlines(keepends=True),
        fromfile=str(script_path),
        tofile=str(ver_path),
        lineterm="",
    ))

    if not diff:
        print_success("Files are identical.")
        log("compare", f"{script_name} vs v{version}: identical")
    else:
        console.print("\n".join(diff), style="bold hot_pink")
        log("compare", f"{script_name} vs v{version}: differences found")