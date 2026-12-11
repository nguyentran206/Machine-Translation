"use client";

import { useEffect, useState } from "react";
import { getJson } from "../../lib/api";

type Model = { id: string; display_name: string };
type ResourceSnapshot = {
  cpu_percent: number | null;
  process_memory_mb: number | null;
  system_memory_percent: number | null;
  uptime_seconds: number | null;
  sampled_at?: string | null;
};
type Summary = {
  sample_count: number;
  successes: number;
  failures: number;
  error_rate: number | null;
  latency_p50_ms: number | null;
  latency_p95_ms: number | null;
  latency_p99_ms: number | null;
  mean_queue_ms: number | null;
  cold_start_count: number;
  truncation_rate: number | null;
  empty_output_rate: number | null;
  model_load_mean_ms: number | null;
  output_tokens_per_second: number | null;
  feedback_count: number;
  updated_at: string | null;
  storage: string;
  resources: ResourceSnapshot | null;
};
type TimePoint = {
  bucket_start: string;
  attempts: number;
  successes: number;
  failures: number;
  mean_latency_ms: number | null;
  p95_latency_ms: number | null;
};
type InferenceEvent = {
  id?: string;
  request_id: string;
  created_at: string;
  model_id: string;
  model_revision?: string | null;
  status: string;
  status_code?: number | null;
  device?: string | null;
  input_tokens?: number | null;
  output_tokens?: number | null;
  queue_ms?: number | null;
  model_load_ms?: number | null;
  inference_ms?: number | null;
  total_latency_ms?: number | null;
  cold_start?: boolean;
  error_type?: string | null;
};

const PAGE_SIZE = 25;
const periods = [
  ["24h", "Last 24 hours"],
  ["7d", "Last 7 days"],
  ["30d", "Last 30 days"],
  ["all", "All history"],
] as const;

function queryString(period: string, modelId: string, offset?: number) {
  const params = new URLSearchParams({ period });
  if (modelId) params.set("model_id", modelId);
  if (offset !== undefined) {
    params.set("limit", String(PAGE_SIZE));
    params.set("offset", String(offset));
  }
  return `?${params.toString()}`;
}

function localTime(value: string | null | undefined) {
  return value ? new Date(value).toLocaleString() : "—";
}

function percent(value: number | null) {
  return value === null ? "—" : `${(value * 100).toFixed(1)}%`;
}

export default function Monitoring() {
  const [models, setModels] = useState<Model[]>([]);
  const [modelId, setModelId] = useState("");
  const [period, setPeriod] = useState("7d");
  const [offset, setOffset] = useState(0);
  const [refresh, setRefresh] = useState(0);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [series, setSeries] = useState<TimePoint[]>([]);
  const [events, setEvents] = useState<InferenceEvent[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getJson<{ models: Model[] }>("/api/v1/models")
      .then((data) => setModels(data.models))
      .catch(() => setError("Could not load the model list."));
  }, []);

  useEffect(() => {
    let cancelled = false;
    const filter = queryString(period, modelId);
    Promise.all([
        getJson<Summary>(`/api/v1/metrics/summary${filter}`),
        getJson<{ points: TimePoint[] }>(`/api/v1/metrics/timeseries${filter}`),
        getJson<{ events: InferenceEvent[] }>(
          `/api/v1/metrics/events${queryString(period, modelId, offset)}`,
        ),
      ])
      .then(([nextSummary, nextSeries, nextEvents]) => {
        if (cancelled) return;
        setSummary(nextSummary);
        setSeries(nextSeries.points);
        setEvents(nextEvents.events);
      })
      .catch((cause: unknown) => {
        if (cancelled) return;
        setError(cause instanceof Error ? cause.message : "Monitoring data is unavailable.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [modelId, offset, period, refresh]);

  function startReload() {
    setLoading(true);
    setError("");
    setRefresh((value) => value + 1);
  }

  function changePeriod(value: string) {
    setLoading(true);
    setError("");
    setPeriod(value);
    setOffset(0);
  }

  function changeModel(value: string) {
    setLoading(true);
    setError("");
    setModelId(value);
    setOffset(0);
  }

  function changePage(value: number) {
    setLoading(true);
    setError("");
    setOffset(value);
  }

  return (
    <main>
      <section className="hero">
        <div className="eyebrow">Persistent inference telemetry</div>
        <h1>Monitoring</h1>
        <p>
          Review request history and service metrics. Raw translation input and
          output are not recorded.
        </p>
      </section>

      <section className="card grid">
        <label>
          Time range
          <select value={period} onChange={(event) => changePeriod(event.target.value)}>
            {periods.map(([value, label]) => (
              <option key={value} value={value}>{label}</option>
            ))}
          </select>
        </label>
        <label>
          Model
          <select value={modelId} onChange={(event) => changeModel(event.target.value)}>
            <option value="">All models</option>
            {models.map((model) => (
              <option key={model.id} value={model.id}>{model.display_name}</option>
            ))}
          </select>
        </label>
        <button className="button secondary" onClick={startReload} disabled={loading}>
          {loading ? "Loading…" : "Refresh"}
        </button>
      </section>

      {error && <div className="status" role="alert">{error}</div>}

      {summary && (
        <>
          <p className="muted">
            Source: {summary.storage === "supabase" ? "Supabase history" : "temporary process memory"}
            {summary.updated_at ? ` · Latest event ${localTime(summary.updated_at)}` : " · No inference events in this range"}
          </p>
          <section className="grid">
            <article className="card"><span className="mono">Attempts</span><h2>{summary.sample_count}</h2></article>
            <article className="card"><span className="mono">Success / failures</span><h2>{summary.successes} / {summary.failures}</h2></article>
            <article className="card"><span className="mono">Error rate</span><h2>{percent(summary.error_rate)}</h2></article>
            <article className="card"><span className="mono">P50 / P95 / P99</span><h2>{summary.latency_p50_ms ?? "—"} / {summary.latency_p95_ms ?? "—"} / {summary.latency_p99_ms ?? "—"} ms</h2></article>
            <article className="card"><span className="mono">Mean queue wait</span><h2>{summary.mean_queue_ms ?? "—"} ms</h2></article>
            <article className="card"><span className="mono">Cold starts</span><h2>{summary.cold_start_count}</h2></article>
            <article className="card"><span className="mono">Mean model load</span><h2>{summary.model_load_mean_ms === null ? "—" : `${summary.model_load_mean_ms} ms`}</h2></article>
            <article className="card"><span className="mono">Output tokens / second</span><h2>{summary.output_tokens_per_second ?? "—"}</h2></article>
            <article className="card"><span className="mono">Truncation rate</span><h2>{percent(summary.truncation_rate)}</h2></article>
            <article className="card"><span className="mono">Empty output rate</span><h2>{percent(summary.empty_output_rate)}</h2></article>
            <article className="card"><span className="mono">Feedback received</span><h2>{summary.feedback_count}</h2></article>
          </section>

          <section className="section card">
            <h2>Resource snapshot</h2>
            {summary.resources ? (
              <p>
                CPU {summary.resources.cpu_percent ?? "—"}% · process RAM {summary.resources.process_memory_mb ?? "—"} MB · system RAM {summary.resources.system_memory_percent ?? "—"}% · uptime {summary.resources.uptime_seconds ?? "—"} s
                {summary.resources.sampled_at ? ` · sampled ${localTime(summary.resources.sampled_at)}` : ""}
              </p>
            ) : <p className="muted">No resource sample recorded yet.</p>}
            <p className="muted">P99 is shown after at least 100 latency samples.</p>
          </section>

          <section className="section">
            <div className="section-head"><h2>Request timeline</h2></div>
            {series.length ? (
              <div className="table-wrap">
                <table>
                  <thead><tr><th>Bucket</th><th>Attempts</th><th>Success</th><th>Failures</th><th>Mean latency</th><th>P95 latency</th></tr></thead>
                  <tbody>{series.map((point) => (
                    <tr key={point.bucket_start}>
                      <td>{localTime(point.bucket_start)}</td><td>{point.attempts}</td><td>{point.successes}</td><td>{point.failures}</td>
                      <td>{point.mean_latency_ms ?? "—"} ms</td><td>{point.p95_latency_ms ?? "—"} ms</td>
                    </tr>
                  ))}</tbody>
                </table>
              </div>
            ) : <p className="muted">No requests to plot in this time range.</p>}
          </section>

          <section className="section">
            <div className="section-head"><h2>Recent inference history</h2></div>
            {events.length ? (
              <div className="table-wrap">
                <table>
                  <thead><tr><th>Time</th><th>Model</th><th>Status</th><th>Device</th><th>Queue</th><th>Latency</th><th>Load</th><th>Tokens in / out</th><th>Error</th></tr></thead>
                  <tbody>{events.map((event) => (
                    <tr key={event.id ?? event.request_id}>
                      <td title={event.request_id}>{localTime(event.created_at)}</td>
                      <td>{models.find((model) => model.id === event.model_id)?.display_name ?? event.model_id}</td>
                      <td>{event.status} {event.status_code ? `(${event.status_code})` : ""}</td>
                      <td>{event.device ?? "—"}</td>
                      <td>{event.queue_ms ?? "—"} ms</td>
                      <td>{event.total_latency_ms ?? "—"} ms</td>
                      <td>{event.model_load_ms ?? "—"} ms</td>
                      <td>{event.input_tokens ?? "—"} / {event.output_tokens ?? "—"}</td>
                      <td>{event.error_type ?? "—"}</td>
                    </tr>
                  ))}</tbody>
                </table>
              </div>
            ) : <p className="muted">No inference requests recorded in this time range.</p>}
            <div className="actions">
              <button className="button secondary" disabled={loading || offset === 0} onClick={() => changePage(Math.max(0, offset - PAGE_SIZE))}>Previous</button>
              <span className="muted">Showing {events.length ? offset + 1 : 0}–{offset + events.length}</span>
              <button className="button secondary" disabled={loading || events.length < PAGE_SIZE} onClick={() => changePage(offset + PAGE_SIZE)}>Next</button>
            </div>
          </section>
        </>
      )}
    </main>
  );
}
