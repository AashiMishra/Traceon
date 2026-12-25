from system_monitor import get_system_metrics

metrics = get_system_metrics()

print("Traceon System Metrics")
print("----------------------")
print("CPU Usage:", metrics["cpu_usage"], "%")
print("Memory Usage:", metrics["memory_usage"], "%")
print("Total Memory:", metrics["total_memory"], "GB")
print("Available Memory:", metrics["available_memory"], "GB")