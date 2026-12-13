"""
Registry I/O layer.
All reads and writes to script-registry.json go through this module.
"""

from __future__ import annotations

import json
import os
import shutil

from .exceptions import RegistryCorruptedError, RegistryNotFoundError, ScriptNotFoundError
from .logger import log
from .models import ScriptEntry
from .paths import REGISTRY
from .ui import console


# Persistence
def dump_registry(data: dict[str, dict]) -> None:
    """Write *data* to the registry atomically with a pre-write backup."""
    temp_file   = REGISTRY.with_suffix(".tmp")
    backup_file = REGISTRY.with_suffix(".bak")

    with open(temp_file, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=4, ensure_ascii=False)
        fh.flush()
        os.fsync(fh.fileno())

    if REGISTRY.exists():
        shutil.copy2(REGISTRY, backup_file)

    temp_file.replace(REGISTRY)
    log("registry", "Registry written successfully")


def load_registry() -> dict[str, dict]:
    """Return the raw registry dict, recovering from backup upon corruption."""
    backup_file = REGISTRY.with_suffix(".bak")

    try:
        with open(REGISTRY, "r", encoding="utf-8") as fh:
            return json.load(fh)

    except json.JSONDecodeError:
        log("registry", "Registry corrupted – attempting backup recovery", "error")
        console.print("Registry is corrupted.", style="bold red")

        if backup_file.exists():
            console.print("Attempting recovery from backup…", style="bold yellow")
            try:
                with open(backup_file, "r", encoding="utf-8") as fh:
                    recovered = json.load(fh)
                shutil.copy2(backup_file, REGISTRY)
                console.print("Backup restored successfully.", style="bold green")
                log("registry", "Backup restored successfully")
                return recovered
            except json.JSONDecodeError:
                log("registry", "Backup also corrupted", "error")
                raise RegistryCorruptedError("Both the registry and its backup are corrupted.")

        raise RegistryCorruptedError("Registry is corrupted and no backup exists.")

    except FileNotFoundError:
        raise RegistryNotFoundError("Registry file does not exist.")

def get_script_names() -> list[str]:
    """Return all registered script names."""
    return list(load_registry().keys())

def get_entry(script_name: str) -> ScriptEntry:
    """
    Return the :class:`ScriptEntry` for *script_name*.
    Raises :exc:`ScriptNotFoundError` if absent.
    """
    registry = load_registry()
    if script_name not in registry:
        raise ScriptNotFoundError(f"'{script_name}' is not in the registry.")
    return ScriptEntry.from_dict(registry[script_name])

def save_entry(script_name: str, entry: ScriptEntry) -> None:
    """Serialise *entry* and write it under *script_name*."""
    registry = load_registry()
    registry[script_name] = entry.to_dict()
    dump_registry(registry)

def delete_entry(script_name: str) -> None:
    """Remove *script_name* from the registry entirely."""
    registry = load_registry()
    if script_name not in registry:
        raise ScriptNotFoundError(f"'{script_name}' is not in the registry.")
    del registry[script_name]
    dump_registry(registry)
    log("registry", f"Deleted entry for '{script_name}'")

def rename_entry(old_name: str, new_name: str) -> None:
    """Rename a registry key atomically."""
    registry = load_registry()
    if old_name not in registry:
        raise ScriptNotFoundError(f"'{old_name}' is not in the registry.")
    registry[new_name] = registry.pop(old_name)
    dump_registry(registry)
    log("registry", f"Renamed '{old_name}' → '{new_name}'")