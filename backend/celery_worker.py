from celery import Celery

celery_app = Celery(
    "traceon",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/1"
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=True
)

celery_app.conf.imports = ("system_tasks",)

celery_app.conf.beat_schedule = {

    "collect-system-metrics-every-30-seconds": {
        "task": "system_tasks.collect_system_metrics_task",
        "schedule": 30.0,
    },

    "detect-anomalies-every-minute": {
        "task": "system_tasks.detect_anomalies_task",
        "schedule": 60.0,
    }

}