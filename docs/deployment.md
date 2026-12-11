# Deployment guide

## Current status

Deployment configuration is prepared, but the application has not been published. No Vercel, Hugging Face, or Supabase account was accessed and no paid resource was created. A local Docker request successfully loaded the downloaded checkpoint and returned a translation. The rebuilt containers now pass local health and in-memory monitoring endpoint checks; Supabase and hosted behavior remain unverified.

## Local setup

Use Node.js 20.9+, npm, and Python 3.11+. Backend environment variables are in `backend/.env.example`; frontend uses `frontend/.env.example`.

```powershell
Copy-Item backend/.env.example backend/.env
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --index-url https://download.pytorch.org/whl/cpu torch==2.6.0
pip install -r requirements.txt
uvicorn app.main:app --reload
```

For backend tests, install `requirements-test.txt` in the same environment and run `python -m pytest -q` from the `backend/` directory. The tests mock model loading and do not download checkpoints.

In another terminal:

```powershell
Copy-Item frontend/.env.example frontend/.env.local
cd frontend
npm ci
npm run dev
```

Open `http://localhost:3000`, API docs at `http://localhost:8000/docs`. The first successful translation downloads the public checkpoint and may take several minutes. Backend uses CPU unless CUDA is available. Model weights cache under `HF_HOME`.

## Docker

Create `backend/.env` from its example, then run `docker compose up --build`. The backend exposes port 8000 on the host and Hugging Face Spaces port 7860 inside its container. The cache uses a Docker volume. Do not bake secrets into images. The frontend's `NEXT_PUBLIC_API_BASE_URL` is a build-time value; for a Docker deployment pass it as a build argument, not only as a container runtime variable.

## Hugging Face Spaces (Docker)

1. Create a Docker Space manually. Root `README.md` declares `sdk: docker` and `app_port: 7860`; review the current account/hardware requirements and cost before launch.
2. Push the repository with the root `Dockerfile` (it copies the API and data registry from the repository build context).
3. Set Space variables for the model cache and registry paths if using non-default paths. Public checkpoint access needs no token. Add private credentials only as Space secrets.
4. Configure a persistent disk if model cache retention is desired; otherwise cold starts re-download weights.
5. Check `/health/live`, `/health/ready`, `/api/v1/models`, then issue one translation request and record the tested revision and timings.

The Docker build installs the CPU-only PyTorch wheel. Free CPU memory and latency depend on current Space hardware limits and model load. Check the current Space settings before selecting hardware. The checkpoint page indicates about 0.2B parameters; actual peak memory has not been measured here.

## Vercel frontend

1. Import the repository and set the project root to `frontend`.
2. Set `NEXT_PUBLIC_API_BASE_URL` to the deployed FastAPI base URL in the Vercel Production environment before building. Next.js embeds `NEXT_PUBLIC_*` values into the browser bundle at build time; redeploy after changing it.
3. Configure backend CORS `CORS_ORIGINS` with the exact Vercel origin.
4. Build command: `npm run build`; output is managed by Next.js. Do not bundle PyTorch/model weights into Vercel functions.
5. Verify overview, playground backend-unavailable state, and actual API translation after the backend is ready.

The Next.js app imports `data/experiments.json` from outside `frontend`. When using `frontend` as Vercel's Root Directory, enable **Include source files outside of the Root Directory in the Build Step**. The frontend sends requests directly to the configured API URL with a 120-second translation timeout. No private Hub or Supabase token is exposed to the browser.

## Supabase optional setup

Create a Supabase project and apply both migrations in order: `202612100001_monitoring.sql`, then `202612110001_monitoring_history.sql`. Verify RLS is enabled without anon/authenticated write policies. Set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` only as backend environment variables/secrets. With both configured, the backend writes inference events, feedback, and periodic resource samples; the dashboard reads summaries, time buckets, and paginated request history through backend RPCs. Verify a real translation appears after a refresh and remains visible after restarting the backend. The background writer retries transient failures but queue overflow, hard process termination, and prolonged database outages can still lose pending events. Feedback comments are persisted, so disclose this to users. No automatic database retention cleanup is configured yet.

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
- No production endpoint, monitoring persistence, or hosting cost has been verified.
