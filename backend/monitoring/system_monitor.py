import psutil
import platform
import time
from collections import deque

SYSTEM_CACHE = {}
LAST_UPDATED = 0

# --- History buffers for prediction (last 60 readings = 60 seconds) ---
CPU_HISTORY = deque(maxlen=60)
MEMORY_HISTORY = deque(maxlen=60)

# --- Pre-initialize all process cpu_percent calls at startup ---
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
            cpu = proc.cpu_percent(interval=None)
            mem_info = proc.memory_info()
            mem_percent = proc.memory_percent()
            processes.append({
                "pid": proc.pid,
                "name": proc.name(),
                "status": proc.status(),
                "cpu_percent": round(cpu / psutil.cpu_count(logical=True), 2),
                "memory_percent": round(mem_percent, 2),
                "memory_mb": round(mem_info.rss / (1024 ** 2), 1)
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    processes.sort(key=lambda x: (x["cpu_percent"], x["memory_percent"]), reverse=True)
    return processes[:limit]


# --- AI Prediction Module (Moving Average + Trend) ---

def _moving_average(history, window=10):
    """Simple moving average over last `window` readings."""
    if len(history) == 0:
        return None
    data = list(history)[-window:]
    return round(sum(data) / len(data), 1)

def _predict_next(history, steps_ahead=10):
    """
    Predicts value `steps_ahead` seconds into the future.
    Uses linear trend over last 20 readings on top of moving average.
    
    How it works:
    - Takes last 20 CPU/memory readings
    - Calculates the average rate of change per second (trend)
    - Projects that trend forward by `steps_ahead` seconds
    - Clamps result between 0 and 100
    """
    if len(history) < 5:
        # Not enough data yet — return current average
        return _moving_average(history)

    data = list(history)[-20:]  # last 20 readings

    # Calculate trend: average change per step
    changes = [data[i+1] - data[i] for i in range(len(data)-1)]
    avg_change = sum(changes) / len(changes)

    # Current baseline = moving average of last 10
    baseline = _moving_average(history, window=10)

    # Project forward
    predicted = baseline + (avg_change * steps_ahead)

    # Clamp between 0 and 100 (can't have -5% or 110% CPU)
    predicted = max(0.0, min(100.0, predicted))
    return round(predicted, 1)

def _get_alert(current, predicted):
    """
    Returns an alert level based on current and predicted values.
    This is the 'intelligent' part — warns before things go critical.
    """
    if predicted >= 90 or current >= 90:
        return "critical"
    elif predicted >= 75 or current >= 75:
        return "warning"
    elif predicted >= 60:
        return "watch"
    else:
        return "normal"

def get_prediction():
    """
    Returns AI prediction data for CPU and memory.
    This is what gets added to every API response.
    """
    cpu_current = _moving_average(CPU_HISTORY, window=5)
    mem_current = _moving_average(MEMORY_HISTORY, window=5)

    cpu_predicted = _predict_next(CPU_HISTORY, steps_ahead=10)
    mem_predicted = _predict_next(MEMORY_HISTORY, steps_ahead=10)

    return {
        "cpu": {
            "current_avg": cpu_current,
            "predicted_10s": cpu_predicted,
            "trend": _get_trend_label(CPU_HISTORY),
            "alert": _get_alert(cpu_current or 0, cpu_predicted or 0)
        },
        "memory": {
            "current_avg": mem_current,
            "predicted_10s": mem_predicted,
            "trend": _get_trend_label(MEMORY_HISTORY),
            "alert": _get_alert(mem_current or 0, mem_predicted or 0)
        },
        "data_points_collected": len(CPU_HISTORY),
        "prediction_ready": len(CPU_HISTORY) >= 5
    }

def _get_trend_label(history):
    """Returns 'rising', 'falling', or 'stable' based on recent trend."""
    if len(history) < 5:
        return "collecting"
    data = list(history)[-10:]
    changes = [data[i+1] - data[i] for i in range(len(data)-1)]
    avg_change = sum(changes) / len(changes)
    if avg_change > 1.5:
        return "rising"
    elif avg_change < -1.5:
        return "falling"
    else:
        return "stable"


# --- Main stats aggregator ---

def get_system_stats():
    os_type = detect_os()
    data = {
        "os_info": get_os_info(),
        "cpu": get_cpu_info(),
        "memory": get_memory_info(),
        "disk": get_disk_info(),
        "network": get_network_info(),
        "processes": get_processes(),
        "prediction": get_prediction()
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

    # Collect current readings and push into history buffers
    cpu_now = psutil.cpu_percent(interval=None)
    mem_now = psutil.virtual_memory().percent

    CPU_HISTORY.append(cpu_now)
    MEMORY_HISTORY.append(mem_now)

    SYSTEM_CACHE = get_system_stats()
    LAST_UPDATED = time.time()

def get_cached_stats():
    return {
        **SYSTEM_CACHE,
        "last_updated": round(LAST_UPDATED, 3)
    }