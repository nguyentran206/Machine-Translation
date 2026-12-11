from collections import deque
from datetime import datetime, timezone
from threading import Lock
from typing import Any


class EventStore:
    """Bounded in-memory telemetry store; data is temporary and contains no raw text."""

    def __init__(self, limit: int = 10000):
        self.events: deque[dict[str, Any]] = deque(maxlen=limit)
        self.feedback: deque[dict[str, Any]] = deque(maxlen=limit)
        self.lock = Lock()

    def add(self, event: dict[str, Any]) -> None:
        with self.lock:
            self.events.append({**event, "created_at": datetime.now(timezone.utc).isoformat()})

    def add_feedback(self, item: dict[str, Any]) -> None:
        with self.lock:
            self.feedback.append({**item, "created_at": datetime.now(timezone.utc).isoformat()})

    def feedback_count(self, model_id: str | None = None, since: datetime | None = None,
                       until: datetime | None = None) -> int:
        with self.lock:
            rows = list(self.feedback)
        return sum(
            (model_id is None or row.get("model_id") == model_id)
            and (since is None or (self._event_time(row) and self._event_time(row) >= since))
            and (until is None or (self._event_time(row) and self._event_time(row) < until))
            for row in rows
        )

    @staticmethod
    def _event_time(event: dict[str, Any]) -> datetime | None:
        value = event.get("created_at")
        if not value:
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None

    def rows(self, model_id: str | None = None, since: datetime | None = None,
             until: datetime | None = None) -> list[dict[str, Any]]:
        with self.lock:
            rows = list(self.events)
        return [e for e in rows
                if (model_id is None or e.get("model_id") == model_id)
                and (since is None or (self._event_time(e) and self._event_time(e) >= since))
                and (until is None or (self._event_time(e) and self._event_time(e) < until))]

    def summary(self, model_id: str | None = None, since: datetime | None = None,
                until: datetime | None = None) -> dict[str, Any]:
        rows = self.rows(model_id, since, until)
        latencies = sorted(e["total_latency_ms"] for e in rows if e.get("total_latency_ms") is not None)
        ok = sum(e["status"] == "success" for e in rows)
        def percentile(p: float):
            return round(latencies[min(len(latencies) - 1, int((len(latencies) - 1) * p))], 2) if latencies else None
        successful = [e for e in rows if e["status"] == "success"]
        inference_total = sum(e.get("inference_ms") or 0 for e in successful)
        token_total = sum(e.get("output_tokens") or 0 for e in successful)
        queue_times = [e["queue_ms"] for e in rows if e.get("queue_ms") is not None]
        return {"sample_count": len(rows), "successes": ok, "failures": len(rows)-ok,
                "error_rate": round((len(rows)-ok)/len(rows), 4) if rows else None,
                "latency_p50_ms": percentile(.5), "latency_p95_ms": percentile(.95),
                "latency_p99_ms": percentile(.99) if len(latencies)>=100 else None,
                "mean_queue_ms":round(sum(queue_times)/len(queue_times),2) if queue_times else None,
                "cold_start_count":sum(bool(e.get("cold_start")) for e in rows),
                "truncation_rate":sum(bool(e.get("truncated")) for e in rows)/len(rows) if rows else None,
                "empty_output_rate":sum(bool(e.get("empty_output")) for e in successful)/len(successful) if successful else None,
                "model_load_mean_ms":round(sum(e.get("model_load_ms") or 0 for e in rows)/len(rows),2) if rows else None,
                "output_tokens_per_second":round(token_total/(inference_total/1000),2) if inference_total else None,
                "updated_at": rows[-1]["created_at"] if rows else None, "storage": "temporary_in_memory"}

    def timeseries(self, model_id: str | None, since: datetime | None, until: datetime | None,
                   bucket: str) -> dict[str, Any]:
        rows = self.rows(model_id, since, until)
        groups: dict[datetime, list[dict[str, Any]]] = {}
        for event in rows:
            created_at = self._event_time(event)
            if created_at is None:
                continue
            if bucket == "day":
                start = created_at.replace(hour=0, minute=0, second=0, microsecond=0)
            elif bucket == "minute":
                start = created_at.replace(second=0, microsecond=0)
            else:
                start = created_at.replace(minute=0, second=0, microsecond=0)
            groups.setdefault(start, []).append(event)
        points = []
        for start, events in sorted(groups.items()):
            latencies = sorted(e["total_latency_ms"] for e in events if e.get("total_latency_ms") is not None)
            p95 = latencies[min(len(latencies) - 1, int((len(latencies) - 1) * .95))] if latencies else None
            points.append({
                "bucket_start": start.isoformat(),
                "attempts": len(events),
                "successes": sum(e.get("status") == "success" for e in events),
                "failures": sum(e.get("status") == "failed" for e in events),
                "mean_latency_ms": round(sum(latencies) / len(latencies), 2) if latencies else None,
                "p95_latency_ms": round(p95, 2) if p95 is not None else None,
            })
        return {"points": points, "sample_count": len(rows), "storage": "temporary_in_memory"}
