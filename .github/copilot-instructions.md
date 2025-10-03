# Copilot Instructions for Ransomware IDS Project

## Project Overview
- **Purpose:** Multi-layered defense system for ransomware detection, monitoring, and response.
- **Major Components:**
  - `modules/`: Core detection logic (file watcher, IDS rules, network/process monitoring, snapshot creation)
  - `orchestrator/`: Orchestration and coordination logic
  - `dashboard/`: (If present) UI or reporting
  - `backup_*` and `*_backup/`: Store logs, snapshots, and backup data

## Key Patterns & Workflows
- **File Monitoring:**
  - `modules/file_watcher.py` uses `watchdog` to track file events. See also `File_Watcher/README.md`.
- **Network & Process Monitoring:**
  - `modules/network_monitor.py` and `modules/process_monitor.py` handle real-time monitoring, logging to `network_backup/` and `process_backup/`.
- **Snapshotting:**
  - `modules/snapshot_creator.py` creates file system snapshots, stored in `backup_snapshots/` and zipped in `snapshot_zips/`.
- **Orchestration:**
  - `orchestrator/orchestrator.py` is the main entry point for coordinating all modules.

## Developer Guidance
- **Run the System:** Start from `orchestrator/orchestrator.py` for full pipeline execution.
- **Logs & Data:**
  - Network/process events: `network_backup/`, `process_backup/`
  - Snapshots: `backup_snapshots/`, `snapshot_zips/`
- **Testing:** No explicit test suite found; validate by running orchestrator and checking logs.
- **Dependencies:**
  - Install from `requirements.txt` (includes `watchdog` and others)
- **Conventions:**
  - Module code in `modules/`, not in root
  - Backups and logs are timestamped for traceability

## Integration & Extensibility
- Add new detection logic as modules in `modules/` and register with the orchestrator.
- Use consistent logging and backup patterns as seen in existing modules.

## Examples
- To add a new monitoring type, create `modules/my_monitor.py` and update `orchestrator/orchestrator.py` to invoke it.
- To analyze logs, parse files in `network_backup/` or `process_backup/`.

---
For more details, see `README.md` and module docstrings. Update this file as workflows evolve.
