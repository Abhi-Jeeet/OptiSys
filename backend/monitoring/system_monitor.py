import psutil
import platform
import time

SYSTEM_CACHE = {}
LAST_UPDATED = 0

def detect_os():
    return platform.system()  

def get_os_info():
    return {
        "System": platform.system(),
        "Release": platform.release(),
        "Version": platform.version()
    }

def get_cpu_info():
    return {
        "CPU_percent": psutil.cpu_percent(interval=1),
        "CPU_cores": psutil.cpu_count(logical=True)
    }

def get_memory_info():
    memory = psutil.virtual_memory()

    return {
        "Total_GB": round(memory.total / (1024**3), 2),
        "Used_GB": round(memory.used / (1024**3), 2),
        "Percent": round(memory.percent, 2)
    }

def get_disk_info():

    disks = []

    for part in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(part.mountpoint)

            disks.append({
                "device": part.device,
                "mountpoint": part.mountpoint,
                "total_GB": round(usage.total / (1024**3), 2),
                "used_GB": round(usage.used / (1024**3), 2),
                "percent": round(usage.percent, 2)
            })

        except PermissionError:
            pass

    return disks

def get_network_info():

    net = psutil.net_io_counters()

    return {
        "bytes_sent": net.bytes_sent,
        "bytes_recv": net.bytes_recv
    }

def get_processes(limit=10):

    processes = []
    cpu_count = psutil.cpu_count()

    for proc in psutil.process_iter(['pid','name']):
        try:
            cpu = proc.cpu_percent(interval=0.1) / cpu_count
            mem = proc.memory_percent()

            processes.append({
                "pid": proc.pid,
                "name": proc.name(),
                "cpu_percent": round(cpu, 2),
                "memory_percent": round(mem, 2)
            })

        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    processes.sort(key=lambda x: x["cpu_percent"], reverse=True)

    return processes[:limit]

def get_system_stats():

    os_type = detect_os()

    data = {
        "os_info": get_os_info(),
        "cpu": get_cpu_info(),
        "memory": get_memory_info(),
        "disk": get_disk_info(),
        "processes": get_processes()
    }

    if os_type == "Linux":
        data["load_avg"] = psutil.getloadavg()

    return data
def update_system_stats():

    global SYSTEM_CACHE, LAST_UPDATED

    data = {
        "os_info": get_os_info(),
        "cpu": get_cpu_info(),
        "memory": get_memory_info(),
        "disk": get_disk_info(),
        "processes": get_processes()
    }

    SYSTEM_CACHE = data
    LAST_UPDATED = time.time()

def get_cached_stats():

    global SYSTEM_CACHE

    return SYSTEM_CACHE