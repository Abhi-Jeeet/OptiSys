import psutil
import platform
import time

SYSTEM_CACHE = {}
LAST_UPDATED = 0

# --- Pre-initialize all process cpu_percent calls at startup ---
# First call to cpu_percent() always returns 0.0 (it needs two measurements).
# By calling it once here with interval=None, we prime all processes so the
# background thread gets real values from the very first update.
def _prime_cpu_measurements():
    for proc in psutil.process_iter(['pid']):
        try:
            proc.cpu_percent(interval=None)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

_prime_cpu_measurements()


def detect_os():
    return platform.system()

def get_os_info():
    return {
        "system": platform.system(),
        "release": platform.release(),
        "version": platform.version()
    }

def get_cpu_info():
    # interval=None is NON-BLOCKING — returns value since last call.
    # The background thread calls this every 1s, so the measurement window
    # is naturally 1 second without ever sleeping here.
    return {
        "cpu_percent": round(psutil.cpu_percent(interval=None), 1),
        "cpu_cores": psutil.cpu_count(logical=True),
        "cpu_cores_physical": psutil.cpu_count(logical=False)
    }

def get_memory_info():
    mem = psutil.virtual_memory()
    return {
        "total_gb": round(mem.total / (1024 ** 3), 2),
        "used_gb": round(mem.used / (1024 ** 3), 2),
        "available_gb": round(mem.available / (1024 ** 3), 2),
        "percent": round(mem.percent, 1)
    }

def get_disk_info():
    disks = []
    for part in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(part.mountpoint)
            disks.append({
                "device": part.device,
                "mountpoint": part.mountpoint,
                "total_gb": round(usage.total / (1024 ** 3), 2),
                "used_gb": round(usage.used / (1024 ** 3), 2),
                "free_gb": round(usage.free / (1024 ** 3), 2),
                "percent": round(usage.percent, 1)
            })
        except PermissionError:
            pass
    return disks

def get_network_info():
    net = psutil.net_io_counters()
    return {
        "bytes_sent": net.bytes_sent,
        "bytes_recv": net.bytes_recv,
        "mb_sent": round(net.bytes_sent / (1024 ** 2), 2),
        "mb_recv": round(net.bytes_recv / (1024 ** 2), 2)
    }

def get_processes(limit=10):
    processes = []

    for proc in psutil.process_iter(['pid', 'name', 'status']):
        try:
            # interval=None is instant — no blocking at all.
            cpu = proc.cpu_percent(interval=None)
            mem_info = proc.memory_info()
            mem_percent = proc.memory_percent()

            processes.append({
                "pid": proc.pid,
                "name": proc.name(),
                "status": proc.status(),
                # Divide by cpu_count so value = % of total CPU capacity
                "cpu_percent": round(cpu / psutil.cpu_count(logical=True), 2),
                "memory_percent": round(mem_percent, 2),
                # Memory in MB for per-process display (GB is too small)
                "memory_mb": round(mem_info.rss / (1024 ** 2), 1)
            })

        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    processes.sort(key=lambda x: (x["cpu_percent"], x["memory_percent"]), reverse=True)
    return processes[:limit]

def get_system_stats():
    os_type = detect_os()
    data = {
        "os_info": get_os_info(),
        "cpu": get_cpu_info(),
        "memory": get_memory_info(),
        "disk": get_disk_info(),
        "network": get_network_info(),
        "processes": get_processes()
    }
    if os_type == "Linux":
        load = psutil.getloadavg()
        data["load_avg"] = {
            "1min": round(load[0], 2),
            "5min": round(load[1], 2),
            "15min": round(load[2], 2)
        }
    return data

def update_system_stats():
    global SYSTEM_CACHE, LAST_UPDATED
    SYSTEM_CACHE = get_system_stats()
    LAST_UPDATED = time.time()

def get_cached_stats():
    return {
        **SYSTEM_CACHE,
        "last_updated": round(LAST_UPDATED, 3)
    }