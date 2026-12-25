
from investigator_tools import find_similar_incidents

incidents = find_similar_incidents()

print("\n========== PREVIOUS INCIDENTS ==========")

if not incidents:
    print("No previous investigated incidents found.")
else:
    for incident in incidents:
        print("\nApplication:", incident.get("application"))
        print("Summary:", incident.get("incident_summary"))
        print("Likely Cause:", incident.get("likely_cause"))
        print("Confidence:", incident.get("confidence"))
        print("Evidence IDs:", incident.get("evidence_ids"))
