
import os
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")

client = MongoClient(MONGO_URI)

database = client["traceon_db"]

monitoring_collection = database["monitoring_events"]
system_metrics_collection = database["system_metrics"]
anomalies_collection = database["anomalies"]

print("MongoDB connected successfully!")
