
from fastapi import APIRouter, Query
from database import monitoring_collection

router = APIRouter(
    prefix="/monitoring",
    tags=["Monitoring"]
)

# Get all monitoring events
@router.get("/events")
def get_events(limit: int = Query(100, ge=1, le=500)):

    events = list(
        monitoring_collection.find()
        .sort("timestamp", -1)
        .limit(limit)
    )

    for event in events:
        event["_id"] = str(event["_id"])

    return {
        "total": len(events),
        "events": events
    }

# Get monitoring summary
@router.get("/summary")
def get_summary():

    total = monitoring_collection.count_documents({})

    successful = monitoring_collection.count_documents({
        "status_code": {"$lt": 400}
    })

    failed = monitoring_collection.count_documents({
        "status_code": {"$gte": 400}
    })

    result = list(
        monitoring_collection.aggregate([
            {
                "$group": {
                    "_id": None,
                    "average_response_time": {
                        "$avg": "$response_time"
                    }
                }
            }
        ])
    )

    average_time = (
        result[0]["average_response_time"]
        if result else 0
    )

    return {
        "total_requests": total,
        "successful_requests": successful,
        "failed_requests": failed,
        "average_response_time": round(average_time or 0, 2)
    }

# Get failed requests
@router.get("/errors")
def get_errors():

    errors = list(
        monitoring_collection.find({
            "status_code": {"$gte": 400}
        }).sort("timestamp", -1).limit(100)
    )

    for error in errors:
        error["_id"] = str(error["_id"])

    return {
        "total_errors": len(errors),
        "errors": errors
    }

# Get slow requests
@router.get("/slow-requests")
def get_slow_requests(
    threshold: float = Query(1000, gt=0)
):

    slow_requests = list(
        monitoring_collection.find({
            "response_time": {"$gte": threshold}
        }).sort("response_time", -1).limit(100)
    )

    for request in slow_requests:
        request["_id"] = str(request["_id"])

    return {
        "total_slow_requests": len(slow_requests),
        "threshold_ms": threshold,
        "requests": slow_requests
    }