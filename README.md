# script-manager / sm

A personal CLI tool for managing, annotating, and version-controlling scripts and modular projects — all from the terminal.

## Overview

`sm` keeps a central registry of every script or project. For **single scripts** it provides full version control with SemVer snapshots, unified diffs, and one-command restores. For **modular projects** (multi-file directories) it tracks metadata, notes, aliases, and to-do lists without the overhead of version snapshotting.

## Project Structure

```
script-manager/
├── main.py              # CLI entry point & argument parser
├── operations.py        # add, del, list, info, open
├── version_control.py   # save, restore, compare (scripts only)
├── edit_registry.py     # interactive registry field editor
├── todo.py              # to-do list management
├── searching.py         # fuzzy/alias name resolution
├── registry.py          # JSON registry I/O
├── models.py            # ScriptEntry and VersionEntry dataclasses
├── paths.py             # centralised path constants
├── logger.py            # daily-rotating action log
├── ui.py                # Rich console helpers
├── exceptions.py        # typed custom exceptions
└── install.sh           # installer script
```

## Requirements

- Python 3.11+
- [`rich`](https://github.com/Textualize/rich)

## Installation

For linux only,

```bash
git clone https://github.com/yourusername/script-manager.git
cd script-manager
chmod +x install.sh
./install.sh
```

The installer will:
1. Install Python dependencies
2. Make `main.py` executable
3. Copy it to `/usr/local/bin/sm`

Then start using the tool.

This creates the following structure under `~/.scriptmgr/`:

```
~/.scriptmgr/
├── script-registry.json       # master registry
├── version-history-storage/   # stored snapshots (scripts only)
└── logs/                      # daily action logs (sm-YYYY-MM-DD.log)
```

## Commands

### `sm add <name> <path> [options]`
Register a script or modular project.

| Flag | Short | Description |
|---|---|---|
| `--type` | `-t` | `script` (default) or `modular` |
| `--alias` | `-a` | One or more aliases |
| `--version` | `-v` | Initial SemVer version (default: `1.0.0`, scripts only) |
| `--notes` | `-n` | Free-text notes |
| `--todo` | `-td` | Initial to-do items |

```bash
sm add my-script ~/scripts/cleanup.py -t script -n "Cleans up temp files" -a clean cl
sm add my-project ~/projects/parser/ -t modular -n "CSV parser suite"
```

> When adding a script, sm automatically creates its version history folder and saves the initial snapshot.

---

### `sm del <name> [options]`
Remove a script or project from management.

| Flag | Short | Description |
|---|---|---|
| `--keep-version-history` | `-k` | Keep stored version files on disk |
| `--rm-script` | `-rm` | Also delete the original script file |

```bash
sm del my-script
sm del my-script -k        # keeps ~/.scriptmgr/version-history-storage/my-script/
sm del my-script -rm       # also deletes the script file itself
```

---

### `sm list`
List all registered scripts and projects.

```bash
sm list
```

---

### `sm info <name | all>`
Show full registry details: path, aliases, notes, version history (scripts), and to-do list.

```bash
sm info my-script
sm info all
```

---

### `sm open <name> [options]`
Open a script or project in VSCode. Version files open in gedit.

| Flag | Short | Description |
|---|---|---|
| `--file` | `-f` | Open the exact file instead of its parent directory |
| `--version` | `-v` | Open a specific version file (scripts only) |

```bash
sm open my-script
sm open my-script -f
sm open my-script -v 1.2.0
```

---

### `sm save <name> [options]`
Snapshot the current script content. **Scripts only.**

| Flag | Short | Description |
|---|---|---|
| `--update` | `-u` | SemVer update: `major`, `minor`, or `patch` (default: `patch`) |
| `--notes` | `-n` | Annotation for this snapshot |
| `--latest` | `-l` | Overwrite the last snapshot instead of creating a new version |
| `--update-timestamp` | `-ut` | Refresh the timestamp when using `--latest` |

```bash
sm save my-script -u minor -n "Added retry logic"
sm save my-script -l -n "Fixed typo"          # overwrites last version in place
```

> Duplicate detection: if the file content is identical to an existing snapshot (compared by SHA-256), sm skips the save.

---

### `sm restore <name> <version> [options]`
Restore a script to a previously saved version. **Scripts only.**

| Flag | Description |
|---|---|
| `--save-current` | Auto-save the current content as a new patch before restoring |

```bash
sm restore my-script 1.2.0
sm restore my-script 1.0.0 --save-current
```

---

### `sm compare <name> <version>`
Show a unified diff between the current script and a stored version. **Scripts only.**

```bash
sm compare my-script 1.1.0
```

---

### `sm version-history <name>`
Print the full version history table for a script. **Scripts only.**

```bash
sm version-history my-script
```

Each row shows: version, filename, notes, timestamp, and a truncated SHA-256.

---

### `sm todo [options]`
View and manage to-do lists. Available for both project types.

| Flag | Short | Description |
|---|---|---|
| `--name` | `-n` | Target script (omit to show all) |
| `--add` | `-a` | Append one or more items |
| `--remove` | `-rm` | Remove items by 1-based index |

```bash
sm todo                                  # show all todo lists
sm todo -n my-script                     # show one
sm todo -n my-script -a "Write tests" "Add logging"
sm todo -n my-script -rm 2              # remove item 2
sm todo -n my-script -a "New item" -rm 1
```

---

### `sm edit <name> <field flag>`
Interactively edit a single registry field. Prompts guide you through the change.

| Flag | Short | Description |
|---|---|---|
| `--script-name` | `-sn` | Rename the registry key |
| `--alias` | `-a` | Add or remove aliases |
| `--path` | `-p` | Update the script/project path |
| `--ver-his-folder` | `-vhf` | Update the version history folder (scripts only) |
| `--version-history` | `-v` | Edit, delete, or add version entries (scripts only) |
| `--curr-version` | `-c` | Set the current version string (scripts only) |
| `--notes` | `-n` | Rewrite the notes field |
| `--project-type` | `-pt` | Convert between `script` and `modular` |

```bash
sm edit my-script --alias
sm edit my-script --notes
sm edit my-script --project-type     # guided conversion; optionally wipes version history
```

> Converting a script to `modular` will ask whether to keep the version history files and whether to delete them from disk. If deleted, all version-control fields are removed from the registry entirely.

---

## Name Resolution

Every command that accepts a `<name>` argument runs it through a fuzzy resolver before looking it up. The match priority is:

1. Exact registry name
2. Exact alias
3. Normalised name (hyphens, underscores, spaces stripped, lowercased)
4. Normalised alias
5. Partial normalised name (unique match only)
6. Fuzzy match (SequenceMatcher score ≥ 0.70)

So `sm info cleanup`, `sm info clean-up`, and `sm info cl` (if `cl` is an alias) all resolve to the same entry.

---

## Logs

Every action is appended to a daily log file:

```
~/.scriptmgr/logs/sm-YYYY-MM-DD.log
```

Format:
```
[2025-06-06 14:32:01] INFO     save :: my-script: new version 1.3.0 saved
[2025-06-06 14:35:10] INFO     todo :: my-script: todo list updated
```

---

## Data Storage

```
~/.scriptmgr/
├── script-registry.json                         # all entries
├── version-history-storage/
│   └── <script-stem>/
│       ├── <stem>_v.1.0.0                       # snapshot files
│       ├── <stem>_v.1.1.0
│       └── ...
└── logs/
    └── sm-YYYY-MM-DD.log
```

Snapshot files store a `#>Notes: <annotation>` header on the first line followed by the original script content. The header is stripped automatically on `restore` and `compare`.

The registry is written atomically (write to `.tmp` → backup to `.bak` → rename). If the registry is corrupted on load, sm automatically attempts recovery from the `.bak` file.