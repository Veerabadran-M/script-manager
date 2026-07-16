"""
Dataclasses representing registry entries.
Each class knows how to serialise itself to a plain dict (for JSON)
and how to rebuild itself from one (from JSON).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Literal

ProjectType = Literal["script", "modular"]

# Version entry dataclass
@dataclass
class VersionEntry:
    version: str            # SemVer string, e.g. "1.2.3"
    filename: str           # Basename of the stored version file
    notes: str              # Free-text annotation
    timestamp: str          # ISO-8601 datetime string
    sha256: str = ""        # SHA-256 hex digest of the version file content

    # Serialisation
    def to_dict(self) -> dict:
        return {
            "version":   self.version,
            "filename":  self.filename,
            "notes":     self.notes,
            "timestamp": self.timestamp,
            "sha256":    self.sha256
        }

    @classmethod
    def from_dict(cls, data: dict) -> VersionEntry:
        return cls(
            version=   data["version"],
            filename=  data["filename"],
            notes=     data["notes"],
            timestamp= data["timestamp"],
            sha256=    data.get("sha256", "")   # backward-compat: old entries lack hash object
        )

# Script entry dataclass
@dataclass
class ScriptEntry:
    # Common fields (both scripts and modular projects)
    alias:                list[str]
    path:                 str           # stored as str; convert to Path when needed
    notes:                str
    todo:                 list[str]
    project_type:         ProjectType   # "script" | "modular"

    # Script-only fields (empty / unused for modular projects)
    version_history_folder: str = ""            # stored as str
    version_history:        list[VersionEntry] = field(default_factory=list)
    current_version:        str = ""

    # Returna stored path as Path object
    @property
    def path_obj(self) -> Path:
        return Path(self.path)

    # Returns stored vhf path as Path object
    @property
    def version_history_folder_obj(self) -> Path:
        return Path(self.version_history_folder)

    # Serialisation
    def to_dict(self) -> dict:
        d: dict = {
            "alias":        self.alias,
            "path":         self.path,
            "notes":        self.notes,
            "TODO":         self.todo,
            "project_type": self.project_type,
        }
        if self.project_type == "script":
            d["version_history_folder"] = self.version_history_folder
            d["version_history"]        = [v.to_dict() for v in self.version_history]
            d["current_version"]        = self.current_version
        return d

    @classmethod
    def from_dict(cls, data: dict) -> ScriptEntry:
        project_type: ProjectType = data.get("project_type", "script")
        version_history = [VersionEntry.from_dict(v) for v in data.get("version_history", [])]
        return cls(
            alias=                   data.get("alias", []),
            path=                    data["path"],
            notes=                   data.get("Notes", data.get("notes", "")),
            todo=                    data.get("TODO", []),
            project_type=            project_type,
            version_history_folder=  data.get("version_history_folder", ""),
            version_history=         version_history,
            current_version=         data.get("current_version", ""),
        )