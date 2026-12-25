
import sys
import joblib
import numpy as np
import pandas as pd

from pathlib import Path
from datetime import datetime, timedelta, timezone

# --------------------------------------------------
# 1. PROJECT PATHS AND IMPORTS
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_DIR / "backend"

sys.path.insert(0, str(BACKEND_DIR))

from database import monitoring_collection, anomalies_collection

MODEL_PATH = PROJECT_DIR / "ml" / "models" / "isolation_forest.joblib"

APPLICATION_NAME = "Traceon-Test-Ecommerce"

THRESHOLD = 0.6958

model = joblib.load(MODEL_PATH)

# Prevent duplicate records for the same application/window
anomalies_collection.create_index(
    [("application", 1), ("window_start", 1)],
    unique=True
)

# --------------------------------------------------
# 2. CALCULATE WINDOW FEATURES
# --------------------------------------------------

def window_features(start, end):

    # Support old ISO-string and new BSON datetime timestamps.

    start_string = start.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    end_string = end.strftime("%Y-%m-%dT%H:%M:%S.%fZ")

    events = list(
        monitoring_collection.find({
            "application": APPLICATION_NAME,
            "$or": [
                {
                    "timestamp": {
                        "$gte": start,
                        "$lt": end
                    }
                },
                {
                    "timestamp": {
                        "$gte": start_string,
                        "$lt": end_string
                    }
                }
            ]
        })
    )

    if not events:
        return None

    response_times = np.array(
        [event["response_time"] for event in events],
        dtype=float
    )

    error_rate = np.mean([
        event["status_code"] >= 500
        for event in events
    ])

    return {
        "req_count": len(events),
        "error_rate": float(error_rate),
        "avg_rt": float(response_times.mean()),
        "p95_rt": float(np.percentile(response_times, 95))
    }


# --------------------------------------------------
# 3. DETECT ANOMALIES
# --------------------------------------------------

def detect_latest():

    end = datetime.now(timezone.utc).replace(
    second=0,
    microsecond=0
)
    start = end - timedelta(minutes=1)

    print(f"\nChecking window: {start} to {end}")

    features = window_features(start, end)

    if features is None:
        print("No monitoring events found in this window.")
        return None

    print("Window features:", features)

    # --------------------------------------------------
    # RULE-BASED DETECTION
    # --------------------------------------------------

    rule_flag = (
        features["error_rate"] > 0.2
        or features["p95_rt"] > 3000
    )

    # --------------------------------------------------
    # ISOLATION FOREST DETECTION
    # --------------------------------------------------

    model_input = pd.DataFrame([{
        "error_rate": features["error_rate"],
        "avg_rt": np.log1p(features["avg_rt"]),
        "p95_rt": np.log1p(features["p95_rt"])
    }])

    anomaly_score = float(
        -model.score_samples(model_input)[0]
    )

    ml_flag = anomaly_score > THRESHOLD

    # --------------------------------------------------
    # HYBRID DETECTION
    # --------------------------------------------------

    is_anomaly = rule_flag or ml_flag

    print("Rule detection:", rule_flag)
    print("Isolation Forest score:", round(anomaly_score, 4))
    print("Isolation Forest detection:", ml_flag)

    if not is_anomaly:
        print("No anomaly detected.")
        return None

    # --------------------------------------------------
    # STORE ANOMALY IN MONGODB
    # --------------------------------------------------

    flagged_by = []

    if rule_flag:
        flagged_by.append("rule")

    if ml_flag:
        flagged_by.append("isolation_forest")

    anomaly_document = {
        "application": APPLICATION_NAME,
        "window_start": start,
        "window_end": end,
        **features,
        "if_score": anomaly_score,
        "flagged_by": flagged_by,
        "status": "new",
        "created_at": datetime.now(timezone.utc)
    }

    result = anomalies_collection.update_one(
        {
            "application": APPLICATION_NAME,
            "window_start": start
        },
        {
            "$setOnInsert": anomaly_document
        },
        upsert=True
    )

    if result.upserted_id:
        print("New anomaly stored:", result.upserted_id)
        return anomaly_document

    print("Anomaly already exists for this window.")
    return None


# --------------------------------------------------
# 4. RUN DIRECTLY
# --------------------------------------------------

if __name__ == "__main__":
    detect_latest()
