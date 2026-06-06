from pathlib import Path

# Master folder for all sm data
MASTER_FOLDER = Path("/home/general/.scriptmgr/")
MASTER_FOLDER.mkdir(parents=True, exist_ok=True)

# Storage for all version history files (scripts only)
VERSION_HISTORY_STORAGE = MASTER_FOLDER / "version-history-storage"
VERSION_HISTORY_STORAGE.mkdir(parents=True, exist_ok=True)

# Logs folder
LOGS_FOLDER = MASTER_FOLDER / "logs"
LOGS_FOLDER.mkdir(parents=True, exist_ok=True)

# Main registry JSON file
REGISTRY = MASTER_FOLDER / "script-registry.json"
if not REGISTRY.exists():
    REGISTRY.write_text("{}")
