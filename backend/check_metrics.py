from database import system_metrics_collection

total = system_metrics_collection.count_documents({})

print("Total system metric records:", total)

latest = system_metrics_collection.find_one(
    sort=[("timestamp", -1)]
)

print("Latest metrics:", latest)