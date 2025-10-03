import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import os
from datetime import datetime
import shutil
import zipfile
import json

# Folders
TEST_FOLDER = "test_folder"
BACKUP_FOLDER = "backup_snapshots"
SNAPSHOT_FOLDER = "snapshot_zips"

# Ensure folders exist
os.makedirs(TEST_FOLDER, exist_ok=True)
os.makedirs(BACKUP_FOLDER, exist_ok=True)
os.makedirs(SNAPSHOT_FOLDER, exist_ok=True)

# ---------------- Snapshot Function ----------------
def create_snapshot(file_path):
    if not os.path.isfile(file_path):
        return None

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = os.path.basename(file_path)
    snapshot_name = f"{timestamp}_{filename}.zip"
    snapshot_path = os.path.join(SNAPSHOT_FOLDER, snapshot_name)

    with zipfile.ZipFile(snapshot_path, 'w') as zipf:
        zipf.write(file_path, arcname=filename)
        metadata = {
            "original_filename": filename,
            "timestamp": timestamp,
            "file_path": os.path.abspath(file_path)
        }
        zipf.writestr("metadata.json", json.dumps(metadata, indent=4))

    print(f"[{datetime.now()}] Snapshot created: {snapshot_name}")
    return snapshot_path

# ---------------- File Watcher Handler ----------------
class FileWatcherHandler(FileSystemEventHandler):
    def on_created(self, event):
        if not event.is_directory:
            self.handle_event(event.src_path, "CREATED")

    def on_modified(self, event):
        if not event.is_directory:
            self.handle_event(event.src_path, "MODIFIED")

    def handle_event(self, file_path, event_type):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = os.path.basename(file_path)
        backup_filename = f"{timestamp}_{filename}"
        backup_path = os.path.join(BACKUP_FOLDER, backup_filename)

        # Backup file
        shutil.copy2(file_path, backup_path)
        print(f"[{datetime.now()}] {event_type}: {filename} → Backed up as {backup_filename}")

        # Create snapshot with metadata
        create_snapshot(file_path)



# ---------------- Main ----------------
if __name__ == "__main__":
    event_handler = FileWatcherHandler()
    observer = Observer()
    observer.schedule(event_handler, TEST_FOLDER, recursive=True)
    observer.start()
    print(f"Watching folder: {TEST_FOLDER} ... Press Ctrl+C to stop")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        print("Stopped watching.")
    observer.join()

