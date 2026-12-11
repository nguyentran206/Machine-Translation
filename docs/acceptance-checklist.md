# Acceptance checklist

Legend: **PASS** = implemented and verified by available evidence; **PARTIAL** = implementation exists but part of the criterion is unverified or absent; **BLOCKED** = requires runtime access, credentials, or hardware not available here; **NOT MET** = not implemented.

| # | Criterion | Status | Evidence / remaining work |
|---:|---|---|---|
| 1 | Inspect all six notebooks | PASS | Four root SFT notebooks and two `DPO/` notebooks parsed, including saved outputs. |
| 2 | Inspect DPO files and notebooks | PASS | Both notebooks and 4,712-record JSONL inspected. |
| 3 | Evidence traceable to notebook cells | PASS | `data/experiments.json`, `data/notebook_extraction_report.json`, and `docs/experiment-evidence.md`. |
| 4 | Complete professional README | PARTIAL | Research, app, install, API, architecture, limitation, and reference sections exist; several detailed methods and run facts remain unavailable. |
| 5 | Six experiment registry | PASS | Six normalized experiment records with nulls and evidence references. |
| 6 | Missing checkpoints marked unavailable | PASS | Model registry distinguishes public checkpoint, notebook-upload evidence, and unverified entries. |
| 7 | One verified checkpoint supports real inference | PASS | A local Docker request loaded the checkpoint and returned a translation on CPU; current rebuilt container passes health checks. |
| 8 | Playground works against actual backend | PARTIAL | A real local Docker translation succeeded and the latest images pass health checks; browser-driven playground flow has not been rechecked after the final rebuild. |
| 9 | Comparison handles unavailable models | PASS | Partial-failure API implemented; backend test covers unavailable entries. |
| 10 | Benchmark dashboard shows verified offline results | PASS | Registry-fed table and filters; conflicting DPO results are omitted. |
| 11 | Monitoring captures real inference events | PARTIAL | Sanitized local event storage was confirmed after real inference; Supabase writer and resource sampler need live-project verification. |
| 12 | Monitoring dashboard shows aggregate metrics and history | PARTIAL | Period/model filters, summary, time buckets, and paginated event history are implemented; both migrations and live Supabase read/write verification remain. No database retention cleanup is configured. |
| 13 | Offline evaluation separated from online monitoring | PASS | Separate registry and event store/API. |
| 14 | No fake metrics presented as real | PASS | Empty states and null unresolved values; no synthetic dashboard samples. |
| 15 | Backend tests pass | PASS | `11 passed` with Python 3.10 system interpreter; no model downloads required. |
| 16 | Frontend type check and production build | PASS | `npm run typecheck` passed; Next.js 16 production build passed after monorepo root configuration. |
| 17 | Critical user flows tested | PARTIAL | Backend API tests and frontend registry tests pass; Playwright end-to-end browser flows are not implemented. |
| 18 | Docker configuration available | PASS | Backend and frontend images rebuilt successfully and both Compose services started. |
| 19 | Vercel configuration available | PARTIAL | Next.js build-time API URL and monorepo root requirements are documented; no Vercel deployment or remote build tested. |
| 20 | Hugging Face Spaces configuration available | PARTIAL | Root Dockerfile and Space metadata expose port 7860; Space creation/build/deploy not tested. |
| 21 | Environment templates documented | PASS | Backend and frontend examples plus deployment variable table. |
| 22 | No credentials committed | PARTIAL | A targeted token-pattern scan found no matches. Gitleaks is configured in CI but was not run locally. |
| 23 | Original notebooks preserved | PASS | No notebook file modified or moved. |
| 24 | Limitations documented | PASS | README, audit, monitoring, deployment, model card, and this checklist. |
| 25 | Recruiter-review suitable | PARTIAL | Evidence-first docs, application, CI and deployment scaffolding are present; actual inference, browser E2E, and hosted deployment remain unverified. |

## Final execution record

- Backend: `python -m pytest -q` — 11 passed, including a check that translations are excluded from telemetry.
- Extractor: `python -m unittest discover -s scripts -p "test_*.py"` — 3 passed.
- Frontend: `npm run lint`, `npm run typecheck`, and `npm test` passed (2 tests).
- Frontend production dependency audit: `npm audit --omit=dev` reported 0 vulnerabilities before the final dev-tool lockfile update. The subsequent `npm install` reported 4 advisories total; a request to rerun detailed `npm audit` was rejected, so the current full audit remains unresolved.
- Frontend: `npm run build` passed on Next.js 16.5.1 after setting Turbopack root to the repository root.
- Python `compileall` passed for backend and scripts.
- Real-model inference benchmark: not run; no formal benchmark was requested. One CPU inference on the downloaded checkpoint succeeded locally; no performance claims are published.
- Latest Docker image rebuild and service startup: passed. Health, in-memory summary/timeseries/events endpoints: passed. Supabase persistence/history test, Playwright E2E, and hosted deployments: not run.
- Local `.env` files are ignored by Git; Supabase URL and service-role key are blank. No secrets were added to the repository.
