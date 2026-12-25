
from fastapi import APIRouter
from database import system_metrics_collection
from system_monitor import get_system_metrics
from datetime import datetime, timezone

router = APIRouter(
    prefix="/system",
    tags=["System Monitoring"]
)

@router.post("/collect")
def collect_system_metrics():

    metrics = get_system_metrics()

    metrics["timestamp"] = datetime.now(timezone.utc)

    result = system_metrics_collection.insert_one(metrics)

    return {
    "message": "System metrics stored successfully",
    "metric_id": str(result.inserted_id),
    "metrics": {
        "cpu_usage": metrics["cpu_usage"],
        "memory_usage": metrics["memory_usage"],
        "total_memory": metrics["total_memory"],
        "available_memory": metrics["available_memory"]
    }
}


@router.get("/history")
def get_system_history():

    records = list(
        system_metrics_collection.find()
        .sort("timestamp", -1)
        .limit(100)
    )

    for record in records:
        record["_id"] = str(record["_id"])
        record["timestamp"] = record["timestamp"].isoformat()

    return {
        "total": len(records),
        "history": records
    }

@router.get("/summary")
def get_system_summary():

    result = list(
        system_metrics_collection.aggregate([
            {
                "$group": {
                    "_id": None,
                    "average_cpu": {"$avg": "$cpu_usage"},
                    "average_memory": {"$avg": "$memory_usage"},
                    "max_cpu": {"$max": "$cpu_usage"},
                    "max_memory": {"$max": "$memory_usage"}
                }
            }
        ])
    )

    if not result:
        return {"message": "No system metrics available"}

    data = result[0]

    return {
        "average_cpu": round(data["average_cpu"], 2),
        "average_memory": round(data["average_memory"], 2),
        "maximum_cpu": round(data["max_cpu"], 2),
        "maximum_memory": round(data["max_memory"], 2)
    }

@router.get("/latest")
def get_latest_metrics():

    record = system_metrics_collection.find_one(
        sort=[("timestamp", -1)]
    )

    if not record:
        return {"message": "No metrics available"}

    record["_id"] = str(record["_id"])
    record["timestamp"] = record["timestamp"].isoformat()

    return record
