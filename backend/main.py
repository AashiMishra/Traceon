
from fastapi import FastAPI
from database import monitoring_collection
from schemas import MonitoringEvent
from monitoring_routes import router as monitoring_router
from system_monitor import get_system_metrics
from system_routes import router as system_router

app = FastAPI(
    title="Traceon API",
    description="AI-powered Software Monitoring Platform",
    version="1.0.0"
)
app.include_router(system_router)

app.include_router(monitoring_router)
@app.get("/")
def home():
    return {
        "message": "Welcome to Traceon!",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.get("/system/metrics")
def system_metrics():
    return get_system_metrics()


@app.post("/monitor")
def receive_monitoring_data(event: MonitoringEvent):

    # Keep timestamp as a native Python datetime.
    # MongoDB will store it as BSON datetime.
    event_data = event.model_dump()

    result = monitoring_collection.insert_one(event_data)

    return {
        "message": "Monitoring data received successfully",
        "event_id": str(result.inserted_id)
    }


