
import os
import json
import pandas as pd

from pathlib import Path
from pymongo import MongoClient
from dotenv import load_dotenv


# --------------------------------
# 1. PATHS AND DATABASE CONNECTION
# --------------------------------

BASE_DIR = Path(__file__).parent
DATASET_DIR = BASE_DIR / "dataset"

FAULTS_FILE = DATASET_DIR / "faults.json"
OUTPUT_FILE = DATASET_DIR / "features.csv"

load_dotenv(BASE_DIR.parent / "backend" / ".env")

MONGO_URI = os.getenv("MONGO_URI")

if not MONGO_URI:
    raise ValueError("MONGO_URI not found in backend/.env")

client = MongoClient(MONGO_URI)

db = client["traceon_db"]
events_collection = db["monitoring_events"]


# --------------------------------
# 2. FETCH MONITORING EVENTS
# --------------------------------

def fetch_events():

    events = list(
        events_collection.find(
            {"application": "Traceon-Test-Ecommerce"},
            {
                "_id": 0,
                "response_time": 1,
                "status_code": 1,
                "timestamp": 1
            }
        )
    )

    if not events:
        raise ValueError("No monitoring events found in MongoDB.")

    df = pd.DataFrame(events)

    df["timestamp"] = pd.to_datetime(
        df["timestamp"], utc=True
    )

    print("Total monitoring events:", len(df))

    return df


# --------------------------------
# 3. CREATE ONE-MINUTE WINDOWS
# --------------------------------

def create_features(df):

    df = df.copy()

    df["is_error"] = (
        df["status_code"] >= 400
    ).astype(int)

    df = df.set_index("timestamp")

    features = df.resample("1min").agg(
        req_count=("status_code", "count"),
        error_rate=("is_error", "mean"),
        avg_rt=("response_time", "mean"),
        p95_rt=(
            "response_time",
            lambda x: x.quantile(0.95)
        )
    )

    features = features.dropna().reset_index()

    features["hour"] = features["timestamp"].dt.hour

    return features


# --------------------------------
# 4. LABEL WINDOWS USING FAULTS
# --------------------------------

def add_labels(features):

    with open(FAULTS_FILE, "r", encoding="utf-8") as file:
        faults = json.load(file)

    features["label"] = 0
    features["fault_type"] = "normal"

    for fault in faults:

        fault_start = pd.to_datetime(
            fault["start_time"], utc=True
        )

        fault_end = pd.to_datetime(
            fault["end_time"], utc=True
        )

        window_end = (
            features["timestamp"] +
            pd.Timedelta(minutes=1)
        )

        overlap = (
            (features["timestamp"] < fault_end) &
            (window_end > fault_start)
        )

        features.loc[overlap, "label"] = 1
        features.loc[overlap, "fault_type"] = fault["fault_type"]

    return features


# --------------------------------
# 5. MAIN
# --------------------------------

def main():

    DATASET_DIR.mkdir(parents=True, exist_ok=True)

    print("\nTRACEON DATASET PREPARATION")

    # Fetch monitoring events
    df = fetch_events()

    # Load fault timings
    with open(FAULTS_FILE, "r", encoding="utf-8") as file:
        faults = json.load(file)

    if not faults:
        raise ValueError("No fault labels found in faults.json.")

    # Find experiment start and end times
    experiment_start = min(
        pd.to_datetime(f["start_time"], utc=True)
        for f in faults
    ) - pd.Timedelta(minutes=2)

    experiment_end = max(
        pd.to_datetime(f["end_time"], utc=True)
        for f in faults
    ) + pd.Timedelta(minutes=2)

    # Filter only experiment events
    df = df[
        (df["timestamp"] >= experiment_start) &
        (df["timestamp"] <= experiment_end)
    ].copy()

    print("Experiment events:", len(df))

    if df.empty:
        raise ValueError("No events found in experiment time range.")

    # Create features
    features = create_features(df)

    # Add anomaly labels
    features = add_labels(features)

    features = features.sort_values("timestamp")

    # Save dataset
    features.to_csv(OUTPUT_FILE, index=False)

    # Display results
    print("\nDataset preparation completed!")

    print("Total windows:", len(features))
    print("Normal windows:", (features["label"] == 0).sum())
    print("Anomaly windows:", (features["label"] == 1).sum())

    print("\nFault distribution:")
    print(features["fault_type"].value_counts())

    print("\nDataset preview:")
    print(features.head(10).to_string(index=False))

    print("\nSaved dataset to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
