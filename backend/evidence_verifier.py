
from bson import ObjectId

from database import (
    monitoring_collection,
    system_metrics_collection,
    anomalies_collection,
    database,
)

code_chunks_collection = database["code_chunks"]

EVIDENCE_COLLECTIONS = [
    monitoring_collection,
    system_metrics_collection,
    anomalies_collection,
    code_chunks_collection,
]


def evidence_exists(evidence_id: str) -> bool:
    """Check whether an evidence ID exists in any supported collection."""

    try:
        object_id = ObjectId(evidence_id)
    except Exception:
        return False

    for collection in EVIDENCE_COLLECTIONS:
        result = collection.find_one(
            {"_id": object_id},
            {"_id": 1}
        )

        if result:
            return True

    return False


def verify_investigation(result):
    """
    Validate all evidence IDs returned by the investigator.
    Reject IDs that do not exist in MongoDB.
    """

    if hasattr(result, "model_dump"):
        data = result.model_dump()
    else:
        data = dict(result)

    submitted_ids = data.get("evidence_ids", [])

    verified_ids = []
    rejected_ids = []

    for evidence_id in submitted_ids:
        if evidence_exists(evidence_id):
            verified_ids.append(evidence_id)
        else:
            rejected_ids.append(evidence_id)

    data["evidence_ids"] = verified_ids

    return {
        "verified": len(rejected_ids) == 0,
        "verified_evidence_ids": verified_ids,
        "rejected_evidence_ids": rejected_ids,
        "investigation": data,
    }
