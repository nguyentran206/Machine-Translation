# Monitoring design and current implementation

## What is measured

Offline translation-quality metrics in `data/experiments.json` come from saved notebook evaluation outputs. Online monitoring measures the operation of the inference service; it does not measure translation quality, drift, or semantic correctness.

Each inference event stores request/model IDs, timestamp, endpoint, status and status code, device, token counts, queue/model-load/inference/total latency, cold-start, truncation, empty-output, and a sanitized error category. Translation input and output are excluded. Feedback records include the rating and optional user comment.

## Local and persistent storage

Without Supabase credentials, events and feedback stay in a bounded in-memory store. They are available to the dashboard during the current backend process and are lost on restart.

When both `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` are configured, a bounded background worker writes inference events and feedback to Supabase. The backend samples CPU and memory every 60 seconds and writes snapshots to `resource_samples`. Inference event writes use `request_id` for idempotent upsert and retry transient failures three times. Events may still be lost if the queue fills, the host terminates abruptly, or the database remains unavailable.

The deployed Cloud Run readiness response reported `telemetry_storage: supabase`, so the service selected persistent mode. This readiness value does not prove an event was written or that the dashboard successfully read it. The production write/read path still needs to be confirmed by translating a sentence, refreshing Monitoring, and checking that the event remains available after a backend restart.

In this mode, the dashboard reads persistent data through backend RPC calls. It supports 24-hour, 7-day, 30-day, and all-history ranges, an optional model filter, time-bucket aggregates, and paginated recent events. Service-role credentials remain on the backend; the browser never accesses Supabase directly.

Apply both migrations in order:

1. `supabase/migrations/202612100001_monitoring.sql`
2. `supabase/migrations/202612110001_monitoring_history.sql`

The first migration creates the tables with RLS enabled and no public write policies. The second adds aggregate/history RPCs, which are executable only by `service_role`. `resource_samples` contains host-level CPU/memory snapshots, not individual user content. The database currently has no automatic retention cleanup; choose and configure a retention period before collecting long-running production telemetry.

## Dashboard API

- `GET /api/v1/metrics/summary?period=7d&model_id=...` returns counts, error rate, latency percentiles, mean queue wait, cold starts, output rate, feedback count, and the latest resource snapshot.
- `GET /api/v1/metrics/timeseries?period=7d&model_id=...` returns hourly or daily request buckets with success/failure counts and latency aggregates.
- `GET /api/v1/metrics/events?period=7d&model_id=...&limit=25&offset=0` returns a page of sanitized inference events.

Supported periods are `24h`, `7d`, `30d`, and `all`. If Supabase is configured but a history query fails, the API returns a monitoring error instead of silently presenting partial in-memory data. When Supabase is not configured, the dashboard clearly identifies process-memory storage and its limited history.

## Metric definitions

- Request count and error rate: events in the selected period, optionally filtered by model.
- P50/P95/P99: continuous percentiles of recorded total backend latency; P99 is hidden until 100 latency samples exist.
- Cold start: first successful load of a model in the current backend process.
- Output token rate: total generated tokens divided by total inference duration.
- Resource snapshot: latest persisted CPU, process memory, system memory, and uptime sample.

## Privacy and operations

Inference events do not store translation input or output. Feedback comments are stored in Supabase when persistence is enabled, so the UI and privacy notice should tell users before collecting comments. Restrict backend access to the service-role key and never place it in a `NEXT_PUBLIC_*` variable. Queue overflow and database failures are logged without logging user text or credentials.

This is application-level telemetry, not a full ML observability platform: it does not currently provide alerts, drift detection, quality scoring, or trace correlation across distributed services.
