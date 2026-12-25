
from datetime import timedelta
from pymongo import DESCENDING

from database import (
    anomalies_collection,
    monitoring_collection,
    system_metrics_collection,
    database,
)

from code_retriever import search_code_semantic


# Incident memory collection
incident_memory_collection = database["incident_memory"]


def make_json_safe(document):
    """Convert MongoDB documents into JSON-compatible dictionaries."""

    if document is None:
        return None

    document["_id"] = str(document["_id"])

    for key, value in document.items():
        if hasattr(value, "isoformat"):
            document[key] = value.isoformat()

    return document


def get_window_events(window_start=None):
    """Retrieve monitoring events for the latest anomaly window."""

    anomaly = anomalies_collection.find_one(
        {},
        sort=[("window_start", DESCENDING)]
    )

    if not anomaly:
        return []

    if window_start is None:
        window_start = anomaly["window_start"]

    window_end = window_start + timedelta(minutes=1)

    start_string = window_start.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    end_string = window_end.strftime("%Y-%m-%dT%H:%M:%S.%fZ")

    events = list(
        monitoring_collection.find({
            "application": anomaly["application"],
            "$or": [
                {
                    "timestamp": {
                        "$gte": window_start,
                        "$lt": window_end
                    }
                },
                {
                    "timestamp": {
                        "$gte": start_string,
                        "$lt": end_string
                    }
                }
            ]
        }).sort("timestamp", DESCENDING).limit(50)
    )

    return [make_json_safe(event) for event in events]


def get_system_metrics():
    """Retrieve the latest system metrics."""

    metrics = list(
        system_metrics_collection.find(
            {}
        ).sort("timestamp", DESCENDING).limit(10)
    )

    return [make_json_safe(metric) for metric in metrics]


def get_stack_traces():
    """Retrieve recent application exceptions and stack traces."""

    events = list(
        monitoring_collection.find({
            "stack_trace": {
                "$exists": True,
                "$nin": [None, ""]
            }
        }).sort("timestamp", DESCENDING).limit(20)
    )

    return [make_json_safe(event) for event in events]


def search_code(query):
    """Search source code using semantic RAG."""

    results = search_code_semantic(
        query=query,
        top_k=5
    )

    return [
        {
            "file": result["file"],
            "start_line": result["start_line"],
            "end_line": result["end_line"],
            "content": result["content"],
            "similarity": result["similarity"]
        }
        for result in results
    ]


def find_similar_incidents():
    """
    Retrieve previously investigated incidents from incident memory.

    Excludes the latest anomaly so that the current incident
    is not returned as its own historical comparison.
    """

    current_anomaly = anomalies_collection.find_one(
        {},
        sort=[("window_start", DESCENDING)]
    )

    query = {}

    if current_anomaly:
        query["anomaly_id"] = {
            "$ne": str(current_anomaly["_id"])
        }

    incidents = list(
        incident_memory_collection.find(query)
        .sort("created_at", DESCENDING)
        .limit(10)
    )

    return [
        make_json_safe(incident)
        for incident in incidents
    ]
