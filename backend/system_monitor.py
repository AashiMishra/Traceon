
import psutil

def get_system_metrics():

    cpu_usage = psutil.cpu_percent(interval=1)

    memory = psutil.virtual_memory()

    return {
        "cpu_usage": cpu_usage,
        "memory_usage": memory.percent,
        "total_memory": round(memory.total / (1024 ** 3), 2),
        "available_memory": round(memory.available / (1024 ** 3), 2)
    }
