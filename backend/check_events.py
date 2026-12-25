from database import monitoring_collection

events = list(monitoring_collection.find())

for event in events:
    event["_id"] = str(event["_id"])
    print(event)