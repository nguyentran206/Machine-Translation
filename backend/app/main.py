import json
import logging
import time
import uuid
from contextlib import asynccontextmanager
from collections import deque
from datetime import datetime, timedelta, timezone
from threading import BoundedSemaphore, Lock
from time import monotonic
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.core.config import get_settings
from app.monitoring.store import EventStore
from app.monitoring.supabase import ResourceSampler, SupabaseUnavailable, SupabaseWriter
from app.schemas.api import CompareRequest, FeedbackRequest, TranslateRequest
from app.services.model_manager import ModelManager, ModelUnavailable
from app.services.translation import TranslationService

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger("vitranslate")
settings = get_settings()
manager = ModelManager(settings.model_registry_path, settings.max_loaded_models)
translator = TranslationService(manager)
store = EventStore(settings.telemetry_retention)
telemetry_writer = SupabaseWriter(settings.supabase_url, settings.supabase_service_role_key)
resource_sampler = ResourceSampler(telemetry_writer)
inference_slots = BoundedSemaphore(max(1, settings.max_concurrent_inferences))
rate_lock = Lock()
recent_requests: deque[float] = deque()
experiments = json.loads(Path(settings.experiments_path).read_text(encoding="utf-8"))["experiments"]
@asynccontextmanager
async def lifespan(_: FastAPI):
    resource_sampler.start()
    yield
    resource_sampler.stop()
    telemetry_writer.close()
    manager.unload_all()


app = FastAPI(title="ViTranslate Lab API", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins, allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["*"])


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, __: RequestValidationError):
    return JSONResponse(status_code=422, content={"detail":{"request_id":str(uuid.uuid4()),"code":"validation_error","message":"Request validation failed"}})


@app.get("/health/live")
def live():
    return {"status": "ok"}


@app.get("/health/ready")
def ready():
    return {"status": "ready", "model_loaded": bool(manager.cache),
            "telemetry_storage": "supabase" if telemetry_writer.enabled else "temporary_in_memory"}


@app.get("/api/v1/models")
def models():
    return {"models": manager.list_models()}


@app.get("/api/v1/experiments")
def get_experiments():
    return {"experiments": experiments}


def do_translate(text: str, model_id: str, generation: dict, request_id: str):
    start = time.perf_counter()
    queued_at = time.perf_counter()
    # Queue requests until a slot is available instead of rejecting busy inference
    # with a transient 503. The queue delay is included in total_latency_ms.
    inference_slots.acquire()
    queue_ms = (time.perf_counter() - queued_at) * 1000
    try:
        result = translator.translate(text, model_id, generation)
        result.update({"request_id": request_id, "model_id": model_id, "queue_ms": round(queue_ms, 2), "total_latency_ms": round((time.perf_counter()-start)*1000, 2)})
        event={**result,"status":"success","error_type":None,"endpoint":"translate","status_code":200}
        sanitized_event={key:value for key,value in event.items() if key != "translation"}
        store.add(sanitized_event)
        telemetry_writer.submit("inference_events", sanitized_event)
        return result
    except KeyError:
        status, error = "failed", "invalid_model_id"
        message, code = "Unknown model ID", 404
    except ValueError as exc:
        status, error, message, code = "failed", "input_limit", str(exc), 422
    except ModelUnavailable:
        status, error, message, code = "failed", "model_unavailable", "Model is unavailable or could not be loaded", 503
    except Exception:
        logger.error(json.dumps({"request_id": request_id, "event": "translation_failure"}))
        status, error, message, code = "failed", "inference_error", "Translation failed", 500
    finally:
        inference_slots.release()
    event={"request_id":request_id,"model_id":model_id,"status":status,"error_type":error,"endpoint":"translate","status_code":code,"total_latency_ms":round((time.perf_counter()-start)*1000,2),"input_tokens":None,"output_tokens":None,"inference_ms":None,"model_load_ms":None,"cold_start":False,"truncated":False,"empty_output":False,"device":None,"model_revision":None}
    store.add(event)
    telemetry_writer.submit("inference_events", event)
    raise HTTPException(status_code=code, detail={"request_id":request_id,"code":error,"message":message})


def check_rate_limit():
    now=monotonic()
    with rate_lock:
        while recent_requests and now-recent_requests[0]>=60:
            recent_requests.popleft()
        if len(recent_requests)>=settings.requests_per_minute:
            raise HTTPException(status_code=429,detail={"code":"rate_limit","message":"Request limit reached; try again later"})
        recent_requests.append(now)


@app.post("/api/v1/translate")
def translate(body: TranslateRequest, request: Request):
    check_rate_limit()
    if len(body.text) > settings.max_input_chars:
        raise HTTPException(status_code=413, detail={"code":"input_too_long","message":"Input exceeds configured character limit"})
    return do_translate(body.text, body.model_id, body.generation.model_dump(), str(uuid.uuid4()))


@app.post("/api/v1/compare")
def compare(body: CompareRequest):
    check_rate_limit()
    results = []
    for model_id in dict.fromkeys(body.model_ids):
        try:
            results.append({"model_id":model_id,"status":"success","result":do_translate(body.text,model_id,body.generation.model_dump(),str(uuid.uuid4()))})
        except HTTPException as exc:
            results.append({"model_id":model_id,"status":"failed","error":exc.detail})
    return {"results":results}


def monitoring_window(period: Literal["24h", "7d", "30d", "all"]):
    now = datetime.now(timezone.utc)
    duration = {"24h": timedelta(hours=24), "7d": timedelta(days=7), "30d": timedelta(days=30)}.get(period)
    return (now - duration if duration else None), now


@app.get("/api/v1/metrics/summary")
def metrics_summary(model_id: str | None = None, period: Literal["24h", "7d", "30d", "all"] = "7d"):
    since, until = monitoring_window(period)
    if telemetry_writer.enabled:
        try:
            return telemetry_writer.rpc("monitoring_summary", {
                "p_since": since.isoformat() if since else None,
                "p_until": until.isoformat(),
                "p_model_id": model_id,
            })
        except SupabaseUnavailable as exc:
            raise HTTPException(status_code=503, detail={"code": "monitoring_unavailable", "message": str(exc)}) from exc

    summary = store.summary(model_id, since, until)
    try:
        import psutil
        process = psutil.Process()
        summary["resources"] = {"cpu_percent": psutil.cpu_percent(interval=None),
                                "process_memory_mb": round(process.memory_info().rss / 1048576, 2),
                                "system_memory_percent": psutil.virtual_memory().percent,
                                "uptime_seconds": round(time.time() - process.create_time(), 1)}
    except Exception:
        summary["resources"] = None
    summary["feedback_count"] = store.feedback_count(model_id, since, until)
    return summary


@app.get("/api/v1/metrics/timeseries")
def metrics_timeseries(model_id: str | None = None, period: Literal["24h", "7d", "30d", "all"] = "7d"):
    since, until = monitoring_window(period)
    bucket = "day" if period in ("30d", "all") else "hour"
    if telemetry_writer.enabled:
        try:
            points = telemetry_writer.rpc("monitoring_timeseries", {
                "p_since": since.isoformat() if since else None,
                "p_until": until.isoformat(),
                "p_model_id": model_id,
                "p_bucket": bucket,
            })
            return {"points": points, "period": period, "bucket": bucket, "storage": "supabase"}
        except SupabaseUnavailable as exc:
            raise HTTPException(status_code=503, detail={"code": "monitoring_unavailable", "message": str(exc)}) from exc
    result = store.timeseries(model_id, since, until, bucket)
    result.update({"period": period, "bucket": bucket})
    return result


@app.get("/api/v1/metrics/events")
def metrics_events(model_id: str | None = None,
                   period: Literal["24h", "7d", "30d", "all"] = "7d",
                   limit: int = Query(default=25, ge=1, le=100),
                   offset: int = Query(default=0, ge=0)):
    since, until = monitoring_window(period)
    if telemetry_writer.enabled:
        try:
            events = telemetry_writer.rpc("monitoring_recent_events", {
                "p_since": since.isoformat() if since else None,
                "p_until": until.isoformat(),
                "p_model_id": model_id,
                "p_limit": limit,
                "p_offset": offset,
            })
            return {"events": events, "limit": limit, "offset": offset, "period": period, "storage": "supabase"}
        except SupabaseUnavailable as exc:
            raise HTTPException(status_code=503, detail={"code": "monitoring_unavailable", "message": str(exc)}) from exc
    events = sorted(store.rows(model_id, since, until), key=lambda event: event.get("created_at", ""), reverse=True)
    return {"events": events[offset:offset + limit], "limit": limit, "offset": offset,
            "period": period, "storage": "temporary_in_memory"}


@app.post("/api/v1/feedback", status_code=202)
def feedback(body: FeedbackRequest):
    feedback_row = {**body.model_dump(), "id": str(uuid.uuid4())}
    store.add_feedback(feedback_row)
    submitted = telemetry_writer.submit("model_feedback", feedback_row)
    storage = "supabase_pending" if submitted else ("supabase_queue_full_memory_fallback" if telemetry_writer.enabled else "temporary_in_memory")
    return {"accepted":True,"storage":storage}
