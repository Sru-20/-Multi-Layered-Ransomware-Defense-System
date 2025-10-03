import os
import zipfile
from datetime import datetime
import json

SNAPSHOT_FOLDER = "snapshot_zips"
os.makedirs(SNAPSHOT_FOLDER, exist_ok=True)

def create_snapshot(file_path):
    if not os.path.isfile(file_path):
        return None

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = os.path.basename(file_path)
    snapshot_name = f"{timestamp}_{filename}.zip"
    snapshot_path = os.path.join(SNAPSHOT_FOLDER, snapshot_name)

    # Create zip with original file
    with zipfile.ZipFile(snapshot_path, 'w') as zipf:
        zipf.write(file_path, arcname=filename)
        # Add metadata inside zip as JSON
        metadata = {
            "original_filename": filename,
            "timestamp": timestamp,
            "file_path": os.path.abspath(file_path)
        }
        zipf.writestr("metadata.json", json.dumps(metadata, indent=4))

    print(f"[{datetime.now()}] Snapshot created: {snapshot_name}")
    return snapshot_path
