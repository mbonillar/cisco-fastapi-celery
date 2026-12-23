"""API: submit asynchronous jobs and inspect each device's Celery state."""
import json
from uuid import uuid4

from celery.result import AsyncResult
from fastapi import FastAPI, HTTPException, status
from redis import Redis

from app.celery_app import celery_app
from app.config import get_settings
from app.inventory import INVENTORY
from app.schemas import JobRequest
from app.tasks import collect_command

app = FastAPI(title="Cisco Automation Lab", version="0.1.0")
settings = get_settings()
redis = Redis.from_url(settings.redis_url, decode_responses=True)


@app.get("/health")
def health() -> dict:
    redis.ping()
    return {"status": "ok", "device_mode": settings.device_mode}


@app.get("/devices")
def list_devices() -> list[dict]:
    return [{"name": d.name, "platform": d.device_type} for d in INVENTORY.values()]


@app.post("/jobs", status_code=status.HTTP_202_ACCEPTED)
def create_job(request: JobRequest) -> dict:
    unknown = sorted(set(request.devices) - set(INVENTORY))
    if unknown:
        raise HTTPException(status_code=422, detail={"unknown_devices": unknown})

    job_id = str(uuid4())
    entries = [
        {"device": name, "task_id": str(uuid4())}
        for name in request.devices
    ]
    manifest = {
        "job_id": job_id,
        "command": request.command.value,
        "devices": entries,
    }
    # Record manifest BEFORE publishing tasks, to make polling immediately possible.
    redis.set(f"lab:job:{job_id}", json.dumps(manifest), ex=settings.job_ttl_seconds)
    published = 0
    try:
        for entry in entries:
            collect_command.apply_async(
                args=[job_id, entry["device"], request.command.value],
                task_id=entry["task_id"],
                queue="network_collection",
            )
            published += 1
    except Exception as exc:
        # Partial publication is possible; expose job state rather than claiming
        # all tasks were accepted. In production use an outbox / reconciliation.
        manifest["submission_error"] = str(type(exc).__name__)
        manifest["published_count"] = published
        redis.set(f"lab:job:{job_id}", json.dumps(manifest), ex=settings.job_ttl_seconds)
        raise HTTPException(
            status_code=503,
            detail={"message": "Unable to publish all tasks", "job_id": job_id},
        ) from exc

    return {"job_id": job_id, "status": "queued", "total_devices": len(entries),
            "status_url": f"/jobs/{job_id}"}


@app.get("/jobs/{job_id}")
def get_job(job_id: str) -> dict:
    raw = redis.get(f"lab:job:{job_id}")
    if not raw:
        raise HTTPException(status_code=404, detail="Job not found or expired")
    manifest = json.loads(raw)
    device_results = []
    counts = {"pending": 0, "running": 0, "completed": 0, "failed": 0}
    submitted = manifest.get("published_count", len(manifest["devices"]))
    for index, item in enumerate(manifest["devices"]):
        if index >= submitted:
            outcome = {"device": item["device"], "status": "not_submitted"}
            counts["failed"] += 1
        else:
            result = AsyncResult(item["task_id"], app=celery_app)
            state = result.state
            mapped = {"PENDING": "pending", "RECEIVED": "pending",
                      "STARTED": "running", "SUCCESS": "completed",
                      "FAILURE": "failed", "RETRY": "pending"}.get(state, "pending")
            counts[mapped] += 1
            outcome = {"device": item["device"], "status": mapped}
            if state == "SUCCESS" and isinstance(result.result, dict):
                outcome["file"] = result.result.get("file")
            elif state == "FAILURE":
                outcome["error_type"] = type(result.result).__name__
        device_results.append(outcome)
    total = len(device_results)
    done = counts["completed"] + counts["failed"]
    overall = "completed" if done == total and counts["failed"] == 0 else (
        "completed_with_errors" if done == total else (
            "running" if counts["running"] or counts["completed"] else "queued"
        )
    )
    if "submission_error" in manifest and done != total:
        overall = "submission_incomplete"
    return {"job_id": job_id, "command": manifest["command"],
            "status": overall, "total_devices": total, "counts": counts,
            "devices": device_results}
