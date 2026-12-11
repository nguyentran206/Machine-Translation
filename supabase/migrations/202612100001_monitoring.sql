create extension if not exists pgcrypto;

create table if not exists public.inference_events (
  id uuid primary key default gen_random_uuid(),
  request_id uuid not null,
  created_at timestamptz not null default now(),
  model_id text not null,
  model_revision text,
  endpoint text not null,
  status text not null check (status in ('success','failed')),
  status_code integer,
  device text,
  input_tokens integer,
  output_tokens integer,
  queue_ms double precision,
  tokenization_ms double precision,
  model_load_ms double precision,
  inference_ms double precision,
  total_latency_ms double precision,
  cold_start boolean not null default false,
  truncated boolean not null default false,
  empty_output boolean not null default false,
  error_type text
);
create index if not exists inference_events_created_at_idx on public.inference_events(created_at desc);
create index if not exists inference_events_model_id_idx on public.inference_events(model_id);
create index if not exists inference_events_status_idx on public.inference_events(status);

create table if not exists public.resource_samples (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  cpu_percent double precision,
  process_memory_bytes bigint,
  system_memory_percent double precision,
  uptime_seconds double precision,
  gpu_allocated_bytes bigint,
  gpu_reserved_bytes bigint
);
create index if not exists resource_samples_created_at_idx on public.resource_samples(created_at desc);

create table if not exists public.model_feedback (
  id uuid primary key default gen_random_uuid(),
  request_id uuid not null,
  created_at timestamptz not null default now(),
  model_id text not null,
  rating text not null check (rating in ('positive','negative')),
  comment text
);
create index if not exists model_feedback_created_at_idx on public.model_feedback(created_at desc);
create index if not exists model_feedback_model_id_idx on public.model_feedback(model_id);

alter table public.inference_events enable row level security;
alter table public.resource_samples enable row level security;
alter table public.model_feedback enable row level security;
-- Intentionally no anon/authenticated write policies. Backend service-role credentials must remain private.

