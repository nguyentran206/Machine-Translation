create unique index if not exists inference_events_request_id_uidx
  on public.inference_events(request_id);

create or replace function public.monitoring_summary(
  p_since timestamptz default null,
  p_until timestamptz default null,
  p_model_id text default null
)
returns jsonb
language sql
stable
security invoker
set search_path = public
as $$
with filtered as (
  select *
  from public.inference_events e
  where (p_since is null or e.created_at >= p_since)
    and (p_until is null or e.created_at < p_until)
    and (p_model_id is null or e.model_id = p_model_id)
), aggregates as (
  select
    count(*) as sample_count,
    count(*) filter (where status = 'success') as successes,
    count(*) filter (where status = 'failed') as failures,
    count(*) filter (where cold_start) as cold_start_count,
    count(*) filter (where truncated) as truncated_count,
    count(*) filter (where status = 'success' and empty_output) as empty_output_count,
    count(*) filter (where status = 'success') as successful_count,
    count(total_latency_ms) as latency_count,
    percentile_cont(0.50) within group (order by total_latency_ms) as latency_p50_ms,
    percentile_cont(0.95) within group (order by total_latency_ms) as latency_p95_ms,
    percentile_cont(0.99) within group (order by total_latency_ms) as latency_p99_ms,
    avg(queue_ms) as mean_queue_ms,
    avg(model_load_ms) as model_load_mean_ms,
    sum(output_tokens)::double precision * 1000.0 / nullif(sum(inference_ms), 0) as output_tokens_per_second,
    max(created_at) as updated_at
  from filtered
)
select jsonb_build_object(
  'sample_count', a.sample_count,
  'successes', a.successes,
  'failures', a.failures,
  'error_rate', a.failures::double precision / nullif(a.sample_count, 0),
  'latency_p50_ms', round(a.latency_p50_ms::numeric, 2),
  'latency_p95_ms', round(a.latency_p95_ms::numeric, 2),
  'latency_p99_ms', case when a.latency_count >= 100 then round(a.latency_p99_ms::numeric, 2) else null end,
  'mean_queue_ms', round(a.mean_queue_ms::numeric, 2),
  'cold_start_count', a.cold_start_count,
  'truncation_rate', a.truncated_count::double precision / nullif(a.sample_count, 0),
  'empty_output_rate', a.empty_output_count::double precision / nullif(a.successful_count, 0),
  'model_load_mean_ms', round(a.model_load_mean_ms::numeric, 2),
  'output_tokens_per_second', round(a.output_tokens_per_second::numeric, 2),
  'updated_at', a.updated_at,
  'storage', 'supabase',
  'feedback_count', (
    select count(*)
    from public.model_feedback f
    where (p_since is null or f.created_at >= p_since)
      and (p_until is null or f.created_at < p_until)
      and (p_model_id is null or f.model_id = p_model_id)
  ),
  'resources', (
    select jsonb_build_object(
      'cpu_percent', r.cpu_percent,
      'process_memory_mb', r.process_memory_bytes::double precision / 1048576.0,
      'system_memory_percent', r.system_memory_percent,
      'uptime_seconds', r.uptime_seconds,
      'sampled_at', r.created_at
    )
    from public.resource_samples r
    order by r.created_at desc
    limit 1
  )
)
from aggregates a;
$$;

create or replace function public.monitoring_timeseries(
  p_since timestamptz default null,
  p_until timestamptz default null,
  p_model_id text default null,
  p_bucket text default 'hour'
)
returns table (
  bucket_start timestamptz,
  attempts bigint,
  successes bigint,
  failures bigint,
  mean_latency_ms double precision,
  p95_latency_ms double precision
)
language sql
stable
security invoker
set search_path = public
as $$
  select
    date_trunc(case when p_bucket in ('minute', 'hour', 'day') then p_bucket else 'hour' end, e.created_at) as bucket_start,
    count(*) as attempts,
    count(*) filter (where e.status = 'success') as successes,
    count(*) filter (where e.status = 'failed') as failures,
    avg(e.total_latency_ms) as mean_latency_ms,
    percentile_cont(0.95) within group (order by e.total_latency_ms) as p95_latency_ms
  from public.inference_events e
  where (p_since is null or e.created_at >= p_since)
    and (p_until is null or e.created_at < p_until)
    and (p_model_id is null or e.model_id = p_model_id)
  group by 1
  order by 1;
$$;

create or replace function public.monitoring_recent_events(
  p_since timestamptz default null,
  p_until timestamptz default null,
  p_model_id text default null,
  p_limit integer default 25,
  p_offset integer default 0
)
returns table (
  id uuid,
  request_id uuid,
  created_at timestamptz,
  model_id text,
  model_revision text,
  endpoint text,
  status text,
  status_code integer,
  device text,
  input_tokens integer,
  output_tokens integer,
  queue_ms double precision,
  model_load_ms double precision,
  inference_ms double precision,
  total_latency_ms double precision,
  cold_start boolean,
  truncated boolean,
  empty_output boolean,
  error_type text
)
language sql
stable
security invoker
set search_path = public
as $$
  select
    e.id, e.request_id, e.created_at, e.model_id, e.model_revision, e.endpoint,
    e.status, e.status_code, e.device, e.input_tokens, e.output_tokens,
    e.queue_ms, e.model_load_ms, e.inference_ms, e.total_latency_ms,
    e.cold_start, e.truncated, e.empty_output, e.error_type
  from public.inference_events e
  where (p_since is null or e.created_at >= p_since)
    and (p_until is null or e.created_at < p_until)
    and (p_model_id is null or e.model_id = p_model_id)
  order by e.created_at desc
  limit least(greatest(coalesce(p_limit, 25), 1), 100)
  offset greatest(coalesce(p_offset, 0), 0);
$$;

revoke all on function public.monitoring_summary(timestamptz, timestamptz, text) from public, anon, authenticated;
revoke all on function public.monitoring_timeseries(timestamptz, timestamptz, text, text) from public, anon, authenticated;
revoke all on function public.monitoring_recent_events(timestamptz, timestamptz, text, integer, integer) from public, anon, authenticated;
grant execute on function public.monitoring_summary(timestamptz, timestamptz, text) to service_role;
grant execute on function public.monitoring_timeseries(timestamptz, timestamptz, text, text) to service_role;
grant execute on function public.monitoring_recent_events(timestamptz, timestamptz, text, integer, integer) to service_role;
