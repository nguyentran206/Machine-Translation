# Implementation plan

Status updated: 2026-12-11

| Phase | Scope | Status | Evidence / blocker |
|---|---|---|---|
| 0. Repository audit | Inspect six SFT/DPO notebooks, preference data, README; document findings and missing facts. | Complete | Six notebook JSONs, saved outputs, DPO JSONL schema, repository files, and named public model page inspected. |
| 1. Experiment registry | Six normalized experiments, model availability, evidence refs, extraction utility. | Implemented and verified | `data/*.json`, generated `data/notebook_extraction_report.json`, `docs/experiment-evidence.md`; extractor validates IDs and preserves NaN as null. |
| 2. Documentation | Research README, model card, reproducibility and deployment docs. | Implemented | `README.md`, `docs/model-card.md`, `docs/deployment.md`, `docs/monitoring.md`, and acceptance checklist. |
| 3–4. Backend | FastAPI, allowlisted lazy model service, translation/comparison API, health and metrics. | Implemented; deployed to Cloud Run | Owner-provided checks returned healthy `/health/live`, ready `/health/ready` (`model_loaded: false`, `telemetry_storage: supabase`), and HTTP 200 from `/api/v1/models`. Production translation is still awaiting an end-to-end record. |
| 5. Frontend | Next.js portfolio, playground, comparison, benchmarks, monitoring and about pages. | Implemented; deployed to Vercel | Owner confirmed successful deployment. Browser-based production translation and monitoring-page checks are not recorded in the repository. |
| 6. Monitoring | Privacy-preserving event schema, in-memory fallback, Supabase persistence, aggregate RPCs, resource sampling, filters, timeline and request history. | Implemented; persistent mode configured | Cloud Run readiness reported `telemetry_storage: supabase`. Verify a new inference event persists and appears in the dashboard after refresh/restart. Database retention policy still needs a decision. |
| 7. Benchmarking | Actual-checkpoint benchmark script with JSON/CSV output. | Implemented; unrun | A checkpoint is available locally, but the formal benchmark script has not been run. No performance numbers are published. |
| 8. Tests and CI | Backend/frontend tests and GitHub Actions, no training/download in CI. | CI reported successful by owner | Owner confirmed backend and frontend CI succeeded. Earlier local test/build results are recorded in the acceptance checklist; no new tests were run for this documentation update. |
| 9. Deployment | Cloud Run API, Vercel frontend, Supabase-backed telemetry. | Deployed; owner-confirmed | Cloud Run service `vitranslate-api` in `asia-southeast1` and Vercel production site are documented in `docs/deployment.md`. Owner-provided health and models endpoint checks succeeded. |
| Final verification | Run available lint/build/tests, inspect secrets and status, update acceptance checklist. | Deployment checks passed; E2E follow-up remains | Owner-provided `/health/live`, `/health/ready`, and `/api/v1/models` checks passed. A production translation and monitoring write/read persistence round trip still need an explicit record; no tests were run for this documentation update. |

## Architecture decisions

- Preserve notebook paths to retain research provenance.
- Keep historical offline experiment evidence separate from live inference telemetry.
- Default to a single lazily loaded model and allow only registry IDs from clients.
- Make remote model availability explicit; never silently substitute an unavailable checkpoint.
- Treat Hub checkpoint availability and Supabase event persistence as unverified unless checked directly; deployment endpoints were owner-verified as recorded above.
- Do not add paid resources or run training.
