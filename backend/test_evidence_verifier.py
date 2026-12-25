
from evidence_verifier import verify_investigation

# Replace this with a real MongoDB evidence ID
# from your existing monitoring_events collection.
test_result = {
    "incident_summary": "HTTP 500 error on /crash",
    "likely_cause": "ValueError in the application",
    "confidence": 0.95,
    "evidence_ids": [
        "6b2ba753b780ba35698cc870",
        "000000000000000000000000"
    ],
    "recommended_checks": [
        "Review the exception in the application."
    ]
}

result = verify_investigation(test_result)

print("\nEVIDENCE VERIFICATION")
print("--------------------")
print("Verified:", result["verified"])
print("Valid IDs:", result["verified_evidence_ids"])
print("Rejected IDs:", result["rejected_evidence_ids"])
print("Investigation:", result["investigation"])
