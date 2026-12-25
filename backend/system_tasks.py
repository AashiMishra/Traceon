from datetime import datetime, timezone
import sys
from pathlib import Path

from celery_worker import celery_app
from database import system_metrics_collection
from system_monitor import get_system_metrics

# Add the ml folder to Python's import path
PROJECT_DIR = Path(__file__).resolve().parent.parent
ML_DIR = PROJECT_DIR / "ml"
sys.path.insert(0, str(ML_DIR))


@celery_app.task
def collect_system_metrics_task():

    metrics = get_system_metrics()
    metrics["timestamp"] = datetime.now(timezone.utc)

    result = system_metrics_collection.insert_one(metrics)

    return {
        "message": "System metrics collected successfully",
        "metric_id": str(result.inserted_id)
    }


@celery_app.task
def detect_anomalies_task():

    from detect_anomalies import detect_latest

    detect_latest()

    return {
        "message": "Anomaly detection completed"
    }