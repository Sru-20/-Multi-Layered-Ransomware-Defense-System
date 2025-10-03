import os
import platform
import subprocess
import psutil
from datetime import datetime

# -------------------- Process Killing --------------------
def kill_suspicious_process(pid):
    try:
        proc = psutil.Process(pid)
        proc_name = proc.name()
        proc.terminate()  # or proc.kill() for force
        print(f"[SELF-HEALING] Terminated suspicious process: PID={pid}, Name={proc_name}")
        log_action(f"Terminated process PID={pid}, Name={proc_name}")
    except psutil.NoSuchProcess:
        print(f"[SELF-HEALING] Process PID={pid} not found")
    except Exception as e:
        print(f"[SELF-HEALING] Error terminating process PID={pid}: {e}")

# -------------------- Network Blocking --------------------
def block_network_connection(ip, port):
    system = platform.system()
    try:
        if system == "Windows":
            cmd = f'netsh advfirewall firewall add rule name="Block {ip}" dir=out action=block remoteip={ip}'
            subprocess.run(cmd, shell=True)
        elif system == "Linux":
            cmd = f'sudo iptables -A OUTPUT -p tcp --dport {port} -d {ip} -j DROP'
            subprocess.run(cmd, shell=True)
        else:
            print("[SELF-HEALING] Unsupported OS for network blocking")
            return
        print(f"[SELF-HEALING] Blocked network connection to {ip}:{port}")
        log_action(f"Blocked network {ip}:{port}")
    except Exception as e:
        print(f"[SELF-HEALING] Error blocking network {ip}:{port}: {e}")

# -------------------- Action Logging --------------------
def log_action(message):
    log_file = os.path.join("process_logs", "self_healing.log")
    with open(log_file, "a") as f:
        f.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - {message}\n")

# -------------------- Alert Handler --------------------
def handle_alert(file_event=None, network_event=None, process_event=None):
    """
    Decide actions based on events
    """
    if process_event:
        kill_suspicious_process(process_event.get("pid"))

    if network_event:
        block_network_connection(network_event.get("remote_ip"), network_event.get("remote_port"))
