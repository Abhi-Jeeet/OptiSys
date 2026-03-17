import psutil
import platform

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
        "Total": memory.total,
        "Used": memory.used,
        "Percent": memory.percent
    }

def get_disk_info():

    disks = []

    for part in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(part.mountpoint)

            disks.append({
                "device": part.device,
                "mountpoint": part.mountpoint,
                "total": usage.total,
                "used": usage.used,
                "percent": usage.percent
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

    for proc in psutil.process_iter(['pid','name','cpu_percent','memory_percent']):
        try:
            processes.append(proc.info)

        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    processes = sorted(processes, key=lambda x: x["cpu_percent"], reverse=True)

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