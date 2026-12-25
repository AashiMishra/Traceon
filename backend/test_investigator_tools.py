
from investigator_tools import (
    get_window_events,
    get_system_metrics,
    get_stack_traces,
    search_code,
    find_similar_incidents,
)

print("\n1. WINDOW EVENTS")
print(get_window_events())

print("\n2. SYSTEM METRICS")
print(get_system_metrics())

print("\n3. STACK TRACES")
print(get_stack_traces())

print("\n4. SOURCE CODE SEARCH")
print(search_code("Traceon stack trace test"))

print("\n5. SIMILAR INCIDENTS")
print(find_similar_incidents())