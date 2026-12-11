# Implementation plan

Status updated: 2026-12-11

| Phase | Scope | Status | Evidence / blocker |
|---|---|---|---|
| 0. Repository audit | Inspect six SFT/DPO notebooks, preference data, README; document findings and missing facts. | Complete | Six notebook JSONs, saved outputs, DPO JSONL schema, repository files, and named public model page inspected. |
| 1. Experiment registry | Six normalized experiments, model availability, evidence refs, extraction utility. | Implemented and verified | `data/*.json`, generated `data/notebook_extraction_report.json`, `docs/experiment-evidence.md`; extractor validates IDs and preserves NaN as null. |
| 2. Documentation | Research README, model card, reproducibility and deployment docs. | Implemented | `README.md`, `docs/model-card.md`, `docs/deployment.md`, `docs/monitoring.md`, and acceptance checklist. |
| 3–4. Backend | FastAPI, allowlisted lazy model service, translation/comparison API, health and metrics. | Implemented; latest monitoring changes need verification | User reports the checkpoint downloaded locally. The inference queue now waits rather than returning a capacity-timeout 503. Confirm a successful translation after rebuilding the latest image. |
| 5. Frontend | Next.js portfolio, playground, comparison, benchmarks, monitoring and about pages. | Implemented; production build passed | `npm run build` passes on Next.js 16.5.1 after the monitoring history UI changes. Automated test suite was not re-run after these changes. |
| 6. Monitoring | Privacy-preserving event schema, in-memory fallback, Supabase persistence, aggregate RPCs, resource sampling, filters, timeline and request history. | Implemented in code; Supabase runtime pending | Local in-memory summary, timeseries, events, and real inference event paths were exercised. Apply both migrations and configure backend secrets to verify persistent reads/writes. Database retention policy still needs a decision. |
| 7. Benchmarking | Actual-checkpoint benchmark script with JSON/CSV output. | Implemented; unrun | No checkpoint downloaded and no model benchmark run. No performance numbers are published. |
| 8. Tests and CI | Backend/frontend tests and GitHub Actions, no training/download in CI. | Implemented and verified locally | Backend 11 tests; extractor 3 tests; frontend 2 tests. Python compileall and frontend lint/type/build pass. CI has not run remotely. |
| 9. Deployment | Docker/HF Space and Vercel preparation; setup docs. | Local Compose rebuilt; external deploy pending | Both images rebuilt and containers started. HF Space metadata and Vercel environment guidance are in place. Hosted deployment still requires account access, Supabase secrets/migrations, and hosted smoke checks. |
| Final verification | Run available lint/build/tests, inspect secrets and status, update acceptance checklist. | Partial | Frontend production build, Docker Compose config/build/start, one real local translation, and local health/monitoring API checks pass. Supabase and hosted integration remain unverified; automated tests were not run after the current changes. |

## Architecture decisions

- Preserve notebook paths to retain research provenance.
- Keep historical offline experiment evidence separate from live inference telemetry.
- Default to a single lazily loaded model and allow only registry IDs from clients.
- Make remote model availability explicit; never silently substitute an unavailable checkpoint.
- Treat Hub, Supabase, and deployment status as unverified until checked through an endpoint with appropriate access.
- Do not add paid resources or run training.
