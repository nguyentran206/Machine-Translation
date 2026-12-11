import json
import logging
import queue
import threading
import time
import urllib.error
import urllib.request

logger = logging.getLogger("vitranslate.telemetry")


class SupabaseUnavailable(RuntimeError):
    """Raised when a persistent monitoring query cannot reach Supabase."""


class SupabaseWriter:
    """Best-effort bounded background writer; failures never fail translation."""

    def __init__(self, url: str, key: str, capacity: int = 200):
        self.url, self.key = url.rstrip("/"), key
        self.pending: queue.Queue[tuple[str, dict] | None] = queue.Queue(maxsize=capacity)
        self.enabled = bool(url and key)
        self.thread: threading.Thread | None = None
        if self.enabled:
            self.thread = threading.Thread(target=self._run, daemon=True, name="telemetry-writer")
            self.thread.start()

    def rpc(self, function: str, payload: dict) -> object:
        if not self.enabled:
            raise SupabaseUnavailable("Supabase telemetry is not configured")
        request = urllib.request.Request(
            f"{self.url}/rest/v1/rpc/{function}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"apikey": self.key, "Authorization": f"Bearer {self.key}",
                     "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                return json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            logger.warning('{"event":"telemetry_read_failed","function":"%s"}', function)
            raise SupabaseUnavailable("Persistent monitoring data is temporarily unavailable") from exc

    def submit(self, table: str, row: dict) -> bool:
        if not self.enabled:
            return False
        try:
            self.pending.put_nowait((table, row))
            return True
        except queue.Full:
            logger.warning('{"event":"telemetry_queue_full"}')
            return False

    def _run(self) -> None:
        while True:
            item = self.pending.get()
            if item is None:
                self.pending.task_done()
                return
            table, row = item
            conflict_key = {"inference_events": "request_id", "model_feedback": "id"}.get(table)
            endpoint = f"{self.url}/rest/v1/{table}"
            if conflict_key:
                endpoint += f"?on_conflict={conflict_key}"
            prefer = "resolution=merge-duplicates,return=minimal" if conflict_key else "return=minimal"
            request = urllib.request.Request(
                endpoint,
                data=json.dumps(row).encode("utf-8"),
                headers={"apikey": self.key, "Authorization": f"Bearer {self.key}",
                         "Content-Type": "application/json", "Prefer": prefer},
                method="POST",
            )
            for attempt in range(3):
                try:
                    with urllib.request.urlopen(request, timeout=5):
                        break
                except (urllib.error.URLError, TimeoutError, ValueError):
                    if attempt == 2:
                        logger.warning('{"event":"telemetry_write_failed","table":"%s"}', table)
                    else:
                        time.sleep(0.25 * (2 ** attempt))
            self.pending.task_done()

    def close(self, timeout: float = 5) -> None:
        if not self.thread or not self.thread.is_alive():
            return
        try:
            self.pending.put(None, timeout=timeout)
        except queue.Full:
            logger.warning('{"event":"telemetry_shutdown_queue_full"}')
            return
        self.thread.join(timeout=timeout)


class ResourceSampler:
    """Persist host resource snapshots while Supabase telemetry is enabled."""

    def __init__(self, writer: SupabaseWriter, interval_seconds: int = 60):
        self.writer = writer
        self.interval_seconds = max(15, interval_seconds)
        self.stop_event = threading.Event()
        self.thread: threading.Thread | None = None

    def start(self) -> None:
        if not self.writer.enabled or self.thread is not None:
            return
        self.thread = threading.Thread(target=self._run, daemon=True, name="resource-sampler")
        self.thread.start()

    def stop(self, timeout: float = 2) -> None:
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=timeout)

    def _run(self) -> None:
        while not self.stop_event.is_set():
            try:
                import psutil

                process = psutil.Process()
                self.writer.submit("resource_samples", {
                    "cpu_percent": psutil.cpu_percent(interval=None),
                    "process_memory_bytes": process.memory_info().rss,
                    "system_memory_percent": psutil.virtual_memory().percent,
                    "uptime_seconds": max(0, time.time() - process.create_time()),
                })
            except Exception:
                logger.warning('{"event":"resource_sample_failed"}')
            if self.stop_event.wait(self.interval_seconds):
                return
