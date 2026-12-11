# Deployment guide

## Current status

**Owner-confirmed deployment (2026-12-11):** the FastAPI backend is deployed to Google Cloud Run and the Next.js frontend is deployed to Vercel. The owner-provided Cloud Run checks returned `{"status":"ok"}` from `/health/live`, `{"status":"ready","model_loaded":false,"telemetry_storage":"supabase"}` from `/health/ready`, and HTTP 200 with the model registry from `/api/v1/models`. `model_loaded: false` is expected before a model is requested because loading is lazy. A local Docker inference previously returned a translation.

The deployed service details are:

- Google Cloud project: `machinetranslation-517409`
- Cloud Run service and region: `vitranslate-api`, `asia-southeast1`
- Backend URL: `https://vitranslate-api-344174407695.asia-southeast1.run.app`
- Vercel production site: `https://machine-translation-bay.vercel.app`
- Vercel root directory: `frontend`
- Frontend build-time variable: `NEXT_PUBLIC_API_BASE_URL` set to the backend URL above, with no trailing slash
- Backend CORS allowlist: include the exact production origin `https://machine-translation-bay.vercel.app`
- Supabase credentials: stored as Cloud Run secrets; do not copy secret values into this repository or expose them as `NEXT_PUBLIC_*` variables.

These checks establish that the service and model registry endpoints respond. They do not establish that a production translation completed or that an event was persisted and then shown in the Vercel monitoring page. Record those two end-to-end checks when performed. Preview deployments use different origins; add a preview origin to CORS only if that preview needs browser access.

## Local setup

Use Node.js 20.9+, npm, and Python 3.11+. Backend environment variables are in `backend/.env.example`; frontend uses `frontend/.env.example`.

```cmd
copy backend\.env.example backend\.env
cd backend
python -m venv .venv
call .venv\Scripts\activate.bat
pip install --index-url https://download.pytorch.org/whl/cpu torch==2.6.0
pip install -r requirements.txt
uvicorn app.main:app --reload
```

For backend tests, install `requirements-test.txt` in the same environment and run `python -m pytest -q` from the `backend/` directory. The tests mock model loading and do not download checkpoints.

In another terminal:

```cmd
copy frontend\.env.example frontend\.env.local
cd frontend
npm ci
npm run dev
```

Open `http://localhost:3000`, API docs at `http://localhost:8000/docs`. The first successful translation downloads the public checkpoint and may take several minutes. Backend uses CPU unless CUDA is available. Model weights cache under `HF_HOME`.

## Docker

Create `backend/.env` from its example, then run `docker compose up --build`. The backend exposes port 8000 on the host and Hugging Face Spaces port 7860 inside its container. The cache uses a Docker volume. Do not bake secrets into images. The frontend's `NEXT_PUBLIC_API_BASE_URL` is a build-time value; for a Docker deployment pass it as a build argument, not only as a container runtime variable.

## Optional: Hugging Face Spaces (Docker)

1. Create a Docker Space manually. Root `README.md` declares `sdk: docker` and `app_port: 7860`; review the current account/hardware requirements and cost before launch.
2. Push the repository with the root `Dockerfile` (it copies the API and data registry from the repository build context).
3. Set Space variables for the model cache and registry paths if using non-default paths. Public checkpoint access needs no token. Add private credentials only as Space secrets.
4. Configure a persistent disk if model cache retention is desired; otherwise cold starts re-download weights.
5. Check `/health/live`, `/health/ready`, `/api/v1/models`, then issue one translation request and record the tested revision and timings.

The Docker build installs the CPU-only PyTorch wheel. Free CPU memory and latency depend on current Space hardware limits and model load. Check the current Space settings before selecting hardware. The checkpoint page indicates about 0.2B parameters; actual peak memory has not been measured here.

## Vercel frontend (deployed)

1. The Vercel project root is `frontend`.
2. Set `NEXT_PUBLIC_API_BASE_URL` to `https://vitranslate-api-344174407695.asia-southeast1.run.app` in the Vercel Production environment. Next.js embeds `NEXT_PUBLIC_*` values into the browser bundle at build time; redeploy after changing it.
3. Configure Cloud Run `CORS_ORIGINS` with the exact production origin `https://machine-translation-bay.vercel.app`.
4. Build command: `npm run build`; output is managed by Next.js. Do not bundle PyTorch/model weights into Vercel functions.
5. The production page is `https://machine-translation-bay.vercel.app`. Verify the playground completes a translation and the Monitoring page loads from that production origin.

The Next.js app imports `data/experiments.json` from outside `frontend`. When using `frontend` as Vercel's Root Directory, enable **Include source files outside of the Root Directory in the Build Step**. The frontend sends requests directly to the configured API URL with a 120-second translation timeout. No private Hub or Supabase token is exposed to the browser.

## Supabase optional setup

For a new environment, create a Supabase project and apply both migrations in order: `202612100001_monitoring.sql`, then `202612110001_monitoring_history.sql`. Verify RLS is enabled without anon/authenticated write policies. Set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` only as backend environment variables/secrets. With both configured, the backend writes inference events, feedback, and periodic resource samples; the dashboard reads summaries, time buckets, and paginated request history through backend RPCs. Verify a real translation appears after a refresh and remains visible after restarting the backend. The background writer retries transient failures but queue overflow, hard process termination, and prolonged database outages can still lose pending events. Feedback comments are persisted, so disclose this to users. No automatic database retention cleanup is configured yet.

The deployed `/health/ready` response reported `telemetry_storage: supabase`, which confirms the backend selected persistent mode. It is not by itself proof that a new event successfully writes to Supabase or that the dashboard can read history. Complete the translation → Supabase row → Monitoring page refresh check to verify the full path.

## Environment variables

| Variable | Purpose | Required |
|---|---|---|
| `APP_ENV` | runtime label | No |
| `MODEL_REGISTRY_PATH` | allowlisted model JSON | No, default supplied |
| `EXPERIMENTS_PATH` | offline evidence JSON | No, default supplied |
| `HF_HOME` | model cache | No |
| `MAX_LOADED_MODELS` | cached checkpoint count; default 1 | No |
| `MAX_INPUT_CHARS` | request character cap | No |
| `MAX_CONCURRENT_INFERENCES` | process-local inference semaphore; default 1 | No |
| `CORS_ORIGINS` | allowed browser origins | No |
| `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` | persistent monitoring writer and history reader; backend only | Optional for in-memory local mode; required for persistent history |
| `NEXT_PUBLIC_API_BASE_URL` | frontend API base | Yes for non-local hosting |

## Troubleshooting and cost

- A first request may be slow while the checkpoint downloads and initializes.
- `503` from translation indicates checkpoint load failure; a busy inference slot now queues the request. `503` from monitoring indicates that its configured Supabase history query failed; inspect private backend logs and database migration status.
- `422` indicates blank text, invalid generation settings, or token-limit overflow.
- Free hosting may sleep, evict cache, or constrain memory. Confirm current provider limits and any charges before enabling paid hardware.
- A production endpoint and model-registry response were checked by the project owner. No successful hosted translation or complete monitoring write/read round trip is recorded here. Review provider billing dashboards for actual charges; this repository has no access to billing data.
