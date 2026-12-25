
from incident_memory import save_incident, get_recent_incidents

from database import anomalies_collection

# Fetch an existing anomaly
anomaly = anomalies_collection.find_one(
    {"_id": __import__("bson").ObjectId(
        "6b2ba78bf702b04b4a6adee0"
    )}
)

if not anomaly:
    print("Test anomaly not found.")
else:
    test_investigation = {
        "incident_summary": "HTTP 500 error on /crash endpoint.",
        "likely_cause": "ValueError in test application.",
        "confidence": 0.95,
        "evidence_ids": ["6b2ba753b780ba35698cc870"],
        "recommended_checks": [
            "Review the /crash endpoint."
        ]
    }

    save_incident(anomaly, test_investigation)

    print("\nRECENT INCIDENT MEMORIES")
    incidents = get_recent_incidents()

    for incident in incidents:
        print("\nApplication:", incident["application"])
        print("Cause:", incident["likely_cause"])
        print("Confidence:", incident["confidence"])
