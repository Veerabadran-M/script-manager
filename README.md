# Script Manager (`sm`)

A command-line tool for developers who accumulate dozens of scripts, one-off tools, and side projects and lose track of what they do, where they live, and what changed. `sm` gives every script or project a permanent home in a personal registry — with aliases, notes, to-do lists, and, for single-file scripts, full built-in version control (save, restore, compare, and history) — all without needing Git.

---

## Table of Contents

- [Why Script Manager](#why-script-manager)
- [Core Concepts](#core-concepts)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Command Reference](#command-reference)
- [How It Works Internally](#how-it-works-internally)
- [Name Resolution (Fuzzy Matching)](#name-resolution-fuzzy-matching)
- [Data Storage & Files](#data-storage--files)
- [Advantages](#advantages)
- [Limitations](#limitations)
- [License](#license)

---

## Why Script Manager

Most developers have a folder somewhere — `~/scripts`, `~/tools`, `~/random` — full of one-off Python files with names like `final_v2.py` or `test_thing_actually_works.py`. Over time you forget what each one does, whether the version you're looking at is the latest, and what you still meant to fix.

`sm` solves this by acting as a lightweight, local **catalog + version-control system** for exactly that kind of code:

- Give every script a memorable **name and aliases** so you never have to remember a file path again.
- Attach **notes** and a running **to-do list** to each one.
- For single-file scripts, automatically **snapshot every save** with SemVer versioning, SHA-256 deduplication, diffing, and one-command restore — a mini version-control system that doesn't require initializing a Git repo.
- For larger, multi-file projects, track them by folder without forcing version control semantics that don't apply.
- Open any script or its parent project instantly in your editor from the terminal.

Everything is local. There is no server, no account, and no network dependency — just a JSON registry and a folder of snapshots living in your home directory.

---

## Core Concepts

`sm` manages two kinds of entries, chosen when you register something with `--type`:

| Project type | Meant for | Version control? |
|---|---|---|
| `script` (default) | A single `.py` file (or any single file) | ✅ Full support: save, restore, compare, version history |
| `modular` | A multi-file project / folder | ❌ Not supported — `sm` only tracks its location, notes, and to-do list |

Every entry — regardless of type — has:
- A **canonical name** (the key you registered it under)
- Zero or more **aliases** (shortcuts you can call it by)
- **Notes** (free-text description)
- A **to-do list** (numbered, addable/removable items)
- A **path** on disk

`script`-type entries additionally have a **version history**: an ordered list of snapshots, each with a SemVer version number, a filename, notes, a timestamp, and a SHA-256 hash of its content.

---

## Installation

### Requirements
- Python 3.10 or later
- pip

### Install from source

```bash
git clone https://github.com/Veerabadran-M/script-manager.git
cd script-manager
pip install .
```

This installs the `sm` command onto your `PATH`. Verify it worked:

```bash
sm --help
```

### Editable install (for development)

If you plan to modify the source and want your changes reflected immediately:

```bash
pip install -e .
```

### Dependencies

`sm` has a single external dependency, [`rich`](https://github.com/Textualize/rich), used for all terminal output (tables, colored text, panels). It is installed automatically by `pip`.

No configuration step is required after installation — the first time `sm` runs, it creates its data directory automatically (see [Data Storage & Files](#data-storage--files)).

---

## Quick Start

```bash
# Register a single script
sm add cleanup ~/scripts/cleanup.py --type script --alias clean --notes "Removes tmp files"

# See everything you're tracking
sm list

# Make an edit to cleanup.py, then snapshot it
sm save cleanup -u minor -n "Added dry-run flag"

# See the diff between the live file and an older version
sm compare cleanup 1.0.0

# Roll back to a previous version, saving the current state first
sm restore cleanup 1.0.0 --save-current

# Add a to-do item
sm todo -n cleanup -a "add unit tests"

# Register a whole project folder (no version control)
sm add my-app ~/projects/my-app --type modular

# Open a script (or a project folder) in VS Code
sm open cleanup

# Full details on everything you manage
sm info all
```

Note that after registering something you can refer to it later by **name, alias, or even a close/partial match** — see [Name Resolution](#name-resolution-fuzzy-matching).

---

## Command Reference

### `sm add <name> <path>`
Register a new script or project.

| Flag | Description |
|---|---|
| `--type, -t` | `script` (default) or `modular` |
| `--alias, -a` | One or more aliases |
| `--version, -v` | Initial SemVer version (scripts only, default `1.0.0`) |
| `--notes, -n` | Free-text notes |
| `--todo, -td` | Initial to-do items |

For `script` type, this immediately creates a dedicated version-history folder and stores the first snapshot.

### `sm del <name>`
Remove a script/project from the registry.

| Flag | Description |
|---|---|
| `--keep-version-history, -k` | Keep stored version files on disk instead of deleting them |
| `--rm-script, -rm` | Also delete the actual source file from disk |

### `sm list`
Prints every registered name (modular projects are tagged accordingly).

### `sm todo [--name/-n NAME]`
View or manage to-do lists.

| Flag | Description |
|---|---|
| `--name, -n` | Target script (omit to view every script's list) |
| `--add, -a` | Item(s) to append |
| `--remove, -rm` | 1-based index/indices to remove (removals apply before additions) |

### `sm save <name>` *(scripts only)*
Snapshot the current file content.

| Flag | Description |
|---|---|
| `--update, -u` | SemVer bump: `major`, `minor`, or `patch` (default `patch`) |
| `--notes, -n` | Notes for this version |
| `--latest, -l` | Overwrite the most recent snapshot instead of creating a new version |
| `--update-timestamp, -ut` | With `--latest`, refresh the stored timestamp |

Identical content is detected via SHA-256 and skipped automatically — you can't accidentally create duplicate versions.

### `sm restore <name> <version>` *(scripts only)*
Overwrite the live file with a previously saved version.

| Flag | Description |
|---|---|
| `--save-current` | Auto-snapshot the current content (as a patch bump) before restoring |

### `sm compare <name> <version>` *(scripts only)*
Prints a unified diff between the live file and a stored version.

### `sm version-history <name>` *(scripts only)*
Displays a table of every saved version: number, filename, notes, timestamp, and SHA-256.

### `sm info <name>`
Prints full details for one entry, or pass `all` to print every entry in sequence.

### `sm open <name>`
Opens the script/project in an editor.

| Flag | Description |
|---|---|
| `--file, -f` | Open the exact file rather than its parent directory (default for modular projects) |
| `--version, -v` | Open a specific saved version instead of the live file (scripts only) |

The parent directory / live file opens in VS Code (`code`); a specific historical version opens read-only in `gedit`.

### `sm edit <name>`
Interactively edit a registry field. Exactly one flag should be passed per call:

`--script-name` `--alias` `--path` `--ver-his-folder` `--version-history` `--curr-version` `--notes` `--project-type`

Each launches an interactive prompt (rename, add/remove alias, change path, edit/add/delete a version-history row, etc.). Converting a script to a modular project (`--project-type`) will ask whether to keep or delete its existing version history.

> To-do items are always managed via `sm todo`, not `sm edit --todo`.

---

## How It Works Internally

`sm` is organized into small, single-responsibility modules:

| Module | Responsibility |
|---|---|
| `main.py` | CLI argument parsing and command dispatch |
| `registry.py` | Atomic read/write of the JSON registry, with automatic backup + recovery on corruption |
| `models.py` | `ScriptEntry` and `VersionEntry` dataclasses (registry ⇄ JSON serialization) |
| `operations.py` | Core CRUD: add, delete, list, info, open |
| `version_control.py` | Save / restore / compare for `script`-type entries |
| `edit_registry.py` | Interactive editing of any registry field |
| `todo.py` | To-do list management |
| `searching.py` | Resolves a user-typed name/alias into the canonical registry key |
| `paths.py` | Defines and creates the on-disk data directories |
| `logger.py` | Daily rotating action log |
| `ui.py` | All `rich`-based terminal rendering (tables, panels, colored text) |
| `exceptions.py` | A typed exception hierarchy (`SmError` and subclasses) used for predictable error handling and exit codes |

**Versioning mechanics:** each `save` reads the live file, computes a SHA-256 hash, and compares it against every stored version's hash — if a match is found, the save is skipped (no duplicate versions are ever created). Otherwise a new snapshot file named `<stem>_v.<version>` is written into that script's dedicated version-history folder, prefixed with a `#>Notes: ...` header line, and the registry is updated with the new `VersionEntry`.

**Registry durability:** every write goes through `dump_registry()`, which writes to a temp file, `fsync`s it, copies the previous registry to a `.bak` file, and only then atomically replaces the real registry file. If the registry JSON is ever found corrupted on load, `sm` automatically attempts recovery from that `.bak` file before giving up.

---

## Name Resolution (Fuzzy Matching)

You never need to type a script's exact registered name. Whenever you pass a `<name>` argument, `sm` resolves it through a priority ladder:

1. Exact name match
2. Exact alias match
3. Normalized name match (case/hyphen/underscore/space-insensitive)
4. Normalized alias match
5. Unique partial match (normalized substring)
6. Fuzzy match via sequence similarity (accepted at ≥ 70% similarity)

If nothing clears that bar, `sm` reports that no match was found rather than guessing.

---

## Data Storage & Files

All data lives under `~/.scriptmgr/`, created automatically on first run:

```
~/.scriptmgr/
├── script-registry.json          # Main registry (all entries)
├── script-registry.bak           # Automatic backup, used for corruption recovery
├── version-history-storage/      # One subfolder per script-type entry, holding every snapshot
│   └── <script-stem>/
│       ├── <stem>_v.1.0.0
│       └── <stem>_v.1.1.0
└── logs/
    └── sm-YYYY-MM-DD.log         # One human-readable log file per day
```

Nothing is ever sent over the network — everything `sm` does is local file and JSON manipulation.

---

## Advantages

- **Zero external services** — pure local CLI, no accounts, no network calls, no daemons.
- **Lighter than Git for single scripts** — no `.git` folder, no commits/branches to think about; just `save` and `restore`.
- **Safe by default** — SHA-256 deduplication prevents redundant snapshots; registry writes are atomic with automatic backup and corruption recovery.
- **Fast recall** — fuzzy name/alias matching means you rarely need to remember exact names or paths.
- **Unified catalog** — one place to see every script/project you own, its notes, and outstanding to-do items.
- **Non-invasive** — modular (multi-file) projects are tracked without forcing version-control semantics that don't fit them; use real Git for those.
- **Transparent storage** — registry and snapshots are plain JSON/text files you can inspect, back up, or sync yourself.
- **Auditable** — every action is written to a daily rotating log.

## Limitations

- **Version control is single-file only.** `modular` projects get no save/restore/compare/version-history — use Git for multi-file projects.
- **Linear version history, no branching.** Unlike Git, there's no branching, merging, or non-linear history — just a sequential SemVer chain per script.
- **No remote sync.** Everything is local to `~/.scriptmgr/`; there's no built-in way to share or sync your registry across machines.
- **Editor integration is hardcoded.** `sm open` shells out to `code` (VS Code) for live files and `gedit` for historical versions; both must be installed and on `PATH`, and there's currently no way to configure a different editor.
- **Plain-text notes header.** Saved snapshots are prefixed with a `#>Notes:` line inside the file itself — appropriate for text/code files, but not binary-safe.
- **Single JSON registry file.** All entries live in one `script-registry.json`; there's no multi-user or concurrent-write protection beyond the atomic-write/backup mechanism.
- **No undo beyond version history.** Deleting an entry (`sm del`) without `--keep-version-history` permanently removes its snapshots.

---