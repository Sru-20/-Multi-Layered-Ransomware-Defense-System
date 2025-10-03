import psutil
import threading
import os
import json
from datetime import datetime

# ---------------- Process Monitor ----------------
def log_event(message, log_file):
    with open(log_file, "a") as f:
        f.write(f"[{datetime.now()}] {message}\n")
    print(f"[Process Monitor] {message}")


def is_suspicious(proc):
    """Basic heuristics to detect suspicious processes"""
    try:
        if proc.cpu_percent(interval=0.1) > 70:   # High CPU usage
            return True
        if proc.memory_percent() > 50:            # High memory usage
            return True
        cmdline = " ".join(proc.cmdline()).lower()
        if "encrypt" in cmdline or "ransom" in cmdline:  # Keyword check
            return True
        if len(proc.open_files()) > 10:  # Too many open files
            return True
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return False
    return False


def monitor_processes(stop_event, storage=None, backup_folder=None):
    """Main loop to monitor processes"""
    log_file = os.path.join(backup_folder or "process_logs", "process_monitor.log")
    os.makedirs(backup_folder or "process_logs", exist_ok=True)

    log_event("Process Monitor started.", log_file)

    while not stop_event.is_set():
        current_suspicious = []
        timestamp = datetime.now()
        for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent", "cmdline"]):
            if is_suspicious(proc):
                proc_info = {
                    "pid": proc.info["pid"],
                    "name": proc.info["name"],
                    "cpu": proc.info["cpu_percent"],
                    "mem": proc.info["memory_percent"],
                    "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S")
                }
                current_suspicious.append(proc_info)
                log_event(f"Suspicious process detected: PID={proc_info['pid']}, Name={proc_info['name']}, CPU={proc_info['cpu']}%, MEM={proc_info['mem']}%", log_file)

        # Update thread-safe storage
        if storage:
            for evt in current_suspicious:
                storage.add_event(evt)

        # Backup suspicious processes to JSON file
        if backup_folder and current_suspicious:
            backup_file = os.path.join(backup_folder, f"suspicious_{timestamp.strftime('%Y%m%d_%H%M%S')}.json")
            with open(backup_file, "w") as f:
                json.dump(current_suspicious, f, indent=2)

        stop_event.wait(5)  # scan interval

    log_event("Process Monitor stopped.", log_file)


def start_process_monitor(storage=None, backup_folder=None):
    """Start process monitor in a separate daemon thread"""
    stop_event = threading.Event()
    thread = threading.Thread(target=monitor_processes, args=(stop_event, storage, backup_folder), daemon=True)
    thread.start()
    return stop_event, thread
