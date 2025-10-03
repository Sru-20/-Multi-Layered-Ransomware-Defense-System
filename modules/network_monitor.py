import psutil
from datetime import datetime

def get_active_connections():
    """
    Returns a list of active outbound connections with:
    PID, local IP:port, remote IP:port, status, timestamp
    """
    connections = []
    for conn in psutil.net_connections(kind='inet'):
        if conn.status == 'ESTABLISHED' and conn.raddr:
            connections.append({
                "pid": conn.pid,
                "local_address": f"{conn.laddr.ip}:{conn.laddr.port}",
                "remote_ip": conn.raddr.ip,
                "remote_port": conn.raddr.port,
                "status": conn.status,
                "timestamp": datetime.now()  # important for orchestrator
            })
    return connections

def log_active_connections():
    connections = get_active_connections()
    if connections:
        print(f"[{datetime.now()}] Active Outbound Connections:")
        for conn in connections:
            print(f"PID: {conn['pid']}, Local: {conn['local_address']}, Remote: {conn['remote_ip']}:{conn['remote_port']}, Status: {conn['status']}")
    else:
        print(f"[{datetime.now()}] No active outbound connections.")

if __name__ == "__main__":
    import time
    while True:
        log_active_connections()
        time.sleep(5)
