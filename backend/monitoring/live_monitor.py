import time
from monitoring.system_monitor import (
    get_os_info,
    get_cpu_info,
    get_memory_info,
    get_disk_info,
    get_processes
)

while True:

    print("\n===== SYSTEM STATS =====")

    print("OS INFO:", get_os_info())
    print("CPU:", get_cpu_info())
    print("Memory:", get_memory_info())
    print("Disk:", get_disk_info())
    print("TOP PROCESSES:", get_processes())

    time.sleep(2)  # refresh every 2 seconds