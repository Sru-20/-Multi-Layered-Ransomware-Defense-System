import os
import threading
import time
from datetime import datetime
from collections import deque
from threading import Lock
import json

from flask import Flask, render_template, jsonify, request
from watchdog.observers import Observer
from modules.file_watcher import FileWatcherHandler, TEST_FOLDER
from modules.network_monitor import get_active_connections
from modules import process_monitor
from modules.ids_rules import handle_alert

# ---------------- Thread-safe Event Storage ----------------
class EventStorage:
    def __init__(self, max_events=1000):
        self.events = deque(maxlen=max_events)
        self.lock = Lock()

    def add_event(self, event):
        with self.lock:
            self.events.append(event)

    def get_recent_events(self, count=20):
        with self.lock:
            return list(self.events)[-count:]

# ---------------- Utility ----------------
def serialize_events(events):
    """Convert datetime to string for JSON serialization"""
    serialized = []
    for e in events:
        e_copy = e.copy()
        if isinstance(e_copy.get("timestamp"), datetime):
            e_copy["timestamp"] = e_copy["timestamp"].strftime("%H:%M:%S")
        serialized.append(e_copy)
    return serialized

# ---------------- Event Storages ----------------
file_events = EventStorage()
network_events = EventStorage()
process_events = EventStorage()

# ---------------- Backup Folders ----------------
PROCESS_BACKUP_FOLDER = "process_backup"
NETWORK_BACKUP_FOLDER = "network_backup"
os.makedirs(PROCESS_BACKUP_FOLDER, exist_ok=True)
os.makedirs(NETWORK_BACKUP_FOLDER, exist_ok=True)

# ---------------- File Watcher Orchestrator ----------------
class FileWatcherOrchestrator(FileWatcherHandler):
    def handle_event(self, file_path, event_type):
        super().handle_event(file_path, event_type)
        event = {
            "type": "FILE",
            "file": file_path,
            "event": event_type,
            "timestamp": datetime.now()
        }
        file_events.add_event(event)
        print(f"[ORCHESTRATOR] File event recorded: {file_path}")
        self.check_alerts(event_source="FILE")

    def check_alerts(self, event_source):
        recent_networks = network_events.get_recent_events(5)
        if recent_networks and event_source == "FILE":
            print("[ALERT] File + Network correlation detected")
            suspicious_network = {
                "remote_ip": recent_networks[-1]["remote"],
                "remote_port": recent_networks[-1].get("remote_port", 0)
            }
            recent_processes = process_events.get_recent_events(5)
            suspicious_process = {"pid": recent_processes[-1]["pid"]} if recent_processes else {"pid": recent_networks[-1]["pid"]}
            handle_alert(process_event=suspicious_process, network_event=suspicious_network)

# ---------------- Network Monitor ----------------
def network_monitor_loop():
    log_file = os.path.join(NETWORK_BACKUP_FOLDER, "network_monitor.log")
    os.makedirs(NETWORK_BACKUP_FOLDER, exist_ok=True)

    while True:
        try:
            connections = get_active_connections()
            timestamp = datetime.now()
            for conn in connections:
                remote_addr = conn.get("remote_ip")
                if not remote_addr:
                    continue
                event = {
                    "type": "NETWORK",
                    "pid": conn.get("pid"),
                    "local": conn.get("local_address", "N/A"),
                    "remote": remote_addr,
                    "remote_port": conn.get("remote_port", 0),
                    "status": conn.get("status", "N/A"),
                    "timestamp": timestamp
                }
                network_events.add_event(event)

                # Backup to JSON
                backup_file = os.path.join(NETWORK_BACKUP_FOLDER, f"network_{timestamp.strftime('%Y%m%d_%H%M%S')}.json")
                with open(backup_file, "w") as f:
                    json.dump([event], f, indent=2)

                # Log
                with open(log_file, "a") as f:
                    f.write(f"[{timestamp}] {json.dumps(event)}\n")

                print(f"[ORCHESTRATOR] Network event: {remote_addr}")

            time.sleep(5)
        except Exception as e:
            print(f"[ERROR] Network monitor: {e}")
            time.sleep(5)

# ---------------- Flask Dashboard ----------------
app = Flask(__name__, template_folder="../dashboard/templates")

@app.route('/')
def dashboard_view():
    return render_template('index.html')

@app.route('/events_data')
def events_data():
    return jsonify({
        "files": serialize_events(file_events.get_recent_events(20)),
        "networks": serialize_events(network_events.get_recent_events(20)),
        "processes": serialize_events(process_events.get_recent_events(20))
    })

@app.route('/manual_kill', methods=['POST'])
def manual_kill():
    pid = request.form.get('pid')
    if pid:
        handle_alert(process_event={"pid": int(pid)})
        return jsonify({"status": "success", "message": f"Process {pid} kill requested"})
    return jsonify({"status": "error", "message": "No PID provided"})

@app.route('/manual_block', methods=['POST'])
def manual_block():
    ip = request.form.get('ip')
    port = int(request.form.get('port', 80))
    if ip:
        handle_alert(network_event={"remote_ip": ip, "remote_port": port})
        return jsonify({"status": "success", "message": f"IP {ip} block requested"})
    return jsonify({"status": "error", "message": "No IP provided"})

# ---------------- Main ----------------
if __name__ == "__main__":
    # File Watcher
    event_handler = FileWatcherOrchestrator()
    observer = Observer()
    observer.schedule(event_handler, TEST_FOLDER, recursive=True)
    observer.start()
    print(f"[ORCHESTRATOR] Watching folder: {TEST_FOLDER}")

    # Network Monitor
    net_thread = threading.Thread(target=network_monitor_loop, daemon=True)
    net_thread.start()
    print("[ORCHESTRATOR] Network monitor started")

    # Process Monitor
    proc_stop, proc_thread = process_monitor.start_process_monitor(
        storage=process_events,
        backup_folder=PROCESS_BACKUP_FOLDER
    )
    print("[ORCHESTRATOR] Process monitor started")

    # Flask Dashboard
    def run_flask():
        app.run(port=5000, debug=False, use_reloader=False)

    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    print("[ORCHESTRATOR] Dashboard running at http://127.0.0.1:5000")

    # Keep alive
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        if proc_stop:
            proc_stop.set()
        print("[ORCHESTRATOR] Stopped")

    observer.join()
    if proc_thread:
        proc_thread.join()
