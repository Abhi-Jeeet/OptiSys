import time
from monitoring.system_monitor import *

print("OS INFO:", get_os_info())
print("CPU:", get_cpu_info())
print("Memory:", get_memory_info())
print("Disk:", get_disk_info())
print("TOP PROCESSES:", get_processes())