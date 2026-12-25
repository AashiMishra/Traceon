
from datetime import datetime, timezone
from pymongo import ASCENDING

from database import database

# MongoDB collection for completed investigations
incident_memory_collection = database["incident_memory"]

# Prevent duplicate memory entries for the same anomaly
incident_memory_collection.create_index(
    [("anomaly_id", ASCENDING)],
    unique=True
)


def save_incident(anomaly, investigation):
    """
    Save a completed Traceon investigation in MongoDB.
    One memory record is maintained per anomaly.
    """

    if hasattr(investigation, "model_dump"):
        investigation = investigation.model_dump()

    anomaly_id = str(anomaly["_id"])

    memory_document = {
        "anomaly_id": anomaly_id,
        "application": anomaly.get("application"),
        "window_start": anomaly.get("window_start"),
        "window_end": anomaly.get("window_end"),

        "incident_summary": investigation.get("incident_summary"),
        "likely_cause": investigation.get("likely_cause"),
        "confidence": investigation.get("confidence"),
        "evidence_ids": investigation.get("evidence_ids", []),
        "recommended_checks": investigation.get(
            "recommended_checks", []
        ),

        "created_at": datetime.now(timezone.utc),
    }

    incident_memory_collection.update_one(
        {"anomaly_id": anomaly_id},
        {"$set": memory_document},
        upsert=True
    )

    print(f"Incident {anomaly_id} saved to memory.")

    return memory_document


def get_recent_incidents(limit=10):
    """Retrieve the most recently saved investigations."""

    incidents = list(
        incident_memory_collection.find({})
        .sort("created_at", -1)
        .limit(limit)
    )

    for incident in incidents:
        incident["_id"] = str(incident["_id"])

    return incidents
