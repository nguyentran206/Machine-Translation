---
title: ViTranslate Lab
emoji: 🌐
colorFrom: green
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
models:
  - nguyentran206/vit5-translation-vi2en-v2.3
---

# ViTranslate Lab

🌐 **Live demo:** [machine-translation-bay.vercel.app](https://machine-translation-bay.vercel.app)

ViTranslate Lab is a Vietnamese-to-English machine translation research project built around VietAI ViT5-base. It studies supervised fine-tuning (SFT), synthetic parallel-data augmentation, and Direct Preference Optimization (DPO), and packages the documented experiments with an interactive model service and portfolio interface.

The project owner implemented the research pipeline across data preparation, training, preference optimization, evaluation, and checkpoint publishing (project-brief statement). The repository preserves the original notebooks as research artifacts. This application layer makes their evidence inspectable and provides a backend that can load the publicly listed ViT5 checkpoint on demand.

> Deployment status (2026-12-11): the frontend is deployed on Vercel and the FastAPI service is deployed on Google Cloud Run, as confirmed by the project owner. The owner verified `/health/live`, `/health/ready`, and `/api/v1/models` on Cloud Run. Readiness reported `model_loaded: false` (models load lazily), and `/api/v1/models` returned HTTP 200. A production browser translation and persisted monitoring-history round trip still need a recorded end-to-end check.

## Research questions

- How does adding synthetic data relate to results within the 200K and 400K experiment groups?
- What can be concluded about DPO on the 400K models when the saved evaluation evidence is ambiguous?
- How do BLEU, chrF, ROUGE-L, and model-graded judgments describe different aspects of translation?
- What compute and training details are documented, and which are missing?

## Experiments and evidence

The six experiment configurations are registered in [`data/experiments.json`](data/experiments.json). Every reported metric includes a notebook/cell reference in [`docs/experiment-evidence.md`](docs/experiment-evidence.md). Missing values are `null`.

| Experiment | BLEU | chrF | ROUGE-L | Test perplexity | Evidence note |
|---|---:|---:|---:|---:|---|
| 200K original SFT | 66.5137 | 78.5580 | 0.8401 | 6.1610 | Saved test output; exact sample count absent |
| 200K synthetic SFT | 66.4596 | 78.5665 | 0.8394 | 6.1332 | Saved test output; exact sample count absent |
| 400K original SFT | 38.8679 | 60.6890 | 0.6228 | 10.8690 | Notebook split seed 42; output corpus identity needs confirmation |
| 400K synthetic SFT | 38.8525 | 60.6919 | 0.6230 | 10.8584 | Saved processed split has 48,569 test rows |
| 400K original SFT + DPO | — | — | — | — | Notebook metric attribution is unresolved |
| 400K synthetic SFT + DPO | — | — | — | — | Saved metric output duplicates the synthetic SFT output exactly |

The 200K and 400K metrics are not directly comparable because the dataset and evaluation conditions differ. SFT metric differences are small and do not support a broad claim that synthetic data improves quality. DPO gains are not claimed. The 400K SFT LLM-based scores (7.215 on 200 examples and 7.3 on 100 examples) are model judgments, not human ratings. `Report_NLP_Endterm.pdf` identifies Gemini 2.5 Flash as the evaluator and lists adequacy, fluency, and faithfulness as scoring criteria on a 0–10 scale; the exact prompt and run configuration are not preserved. An attempted 200K LLM evaluation returned NaN after rate-limit errors.

![Saved SFT metric outputs, separated by dataset group](docs/assets/sft-metric-results.svg)

## Data and preprocessing

- 200K source: [`harouzie/vi_en-translation`](https://huggingface.co/datasets/harouzie/vi_en-translation). A saved source output reports 203,272 train, 25,409 test, and 25,409 validation rows. Its current dataset page lists MIT; verify upstream source-data terms before redistribution.
- 400K source: [`Eugenememe/mix-en-vi-500k`](https://huggingface.co/datasets/Eugenememe/mix-en-vi-500k). A saved source output reports 495,942 train and 55,105 validation rows. The notebooks split train with 10% test and seed 42. The current dataset page does not display a clear license.
- Synthetic source is identified in the historical model card as [a Kaggle dataset](https://www.kaggle.com/datasets/nguyentran20604/synthentic-data). The brief says approximately 5,000 samples were prepared per dataset configuration before filtering; exact retained counts are not available for all runs.
- Synthetic dataset licensing and generated-content terms were not verified; the Kaggle page was inaccessible to the browser check.
- Notebook preprocessing cleans and normalizes text, checks languages, and creates Vietnamese input / English target examples. SFT tokenization uses the `vi_en: ` task prefix and 64-token maximum lengths with truncation.
- Exact filter counts, deduplication coverage, contamination checks, and source/synthetic joins are not consistently recorded. Review the notebooks before reproducing historical results.

```mermaid
flowchart LR
  A[Public parallel corpus] --> C[Notebook cleanup and language checks]
  B[Synthetic parallel pairs] --> C
  C --> D[Vi to En fields and vi_en prefix]
  D --> E[64-token SFT tokenization]
  E --> F[ViT5-base Seq2SeqTrainer]
  F --> G[Saved checkpoints and offline metrics]
  G --> H[Optional chosen/rejected preference pairs]
  H --> I[TRL DPOTrainer]
```

## Model and training

ViT5-base is an encoder-decoder text-to-text Transformer. The notebooks load it with `AutoModelForSeq2SeqLM` and `AutoTokenizer`. The public [ViT5 Translation v2.3 checkpoint](https://huggingface.co/nguyentran206/vit5-translation-vi2en-v2.3) is publicly listed and provides Transformers loading instructions. The page reports approximately 0.2B parameters and no hosted inference provider; this project backend loads it from the Hub when configured. One local Docker inference returned a translation. The Cloud Run readiness check reported `model_loaded: false`, so live model loading occurs on demand and a successful production translation should be checked separately.

SFT code uses `Seq2SeqTrainer`. Logged configurations include learning rate 1e-4, 64-token inputs/targets, mixed precision, and either 10 epochs/batch 32 for 200K runs or 3 epochs/batch 16 for 400K runs, with gradient accumulation 2. Checkpoint-selection strategy and some run-specific settings vary. Kaggle T4 hardware is stated in the project brief; per-run duration is not consistently available.

DPO is direct preference optimization, not conventional online reinforcement learning. The DPO notebooks call TRL `DPOTrainer` for encoder-decoder ViT5 and load JSONL records with `prompt`, `chosen`, and `rejected`. The visible `DPOConfig` only sets `output_dir`, so beta, optimizer, learning rate, epochs, batch size, TRL version, and any encoder-decoder adaptation are not reproducibly established. The preference data’s selection and scoring provenance are also incomplete. See [`docs/model-card.md`](docs/model-card.md).

## Application

The monorepo contains a Next.js portfolio interface and FastAPI inference API. The API uses an allowlisted model registry, lazy model loading, CPU/GPU selection, token-limit checks, comparison with partial failures, and privacy-preserving inference telemetry. Offline experiment evidence remains separate from live request metrics. Monitoring can use bounded process memory locally or persist inference history, resource snapshots, and feedback to Supabase; the dashboard supports time/model filters, summaries, time buckets, and paginated event history.

```mermaid
flowchart LR
  U[Browser] --> N[Next.js frontend]
  N -->|configured backend URL| A[FastAPI]
  A --> R[Allowlisted model registry]
  R --> H[Hugging Face checkpoint]
  A --> T[Local or Supabase telemetry]
  N --> E[Static offline experiment registry]
```

## Error analysis

Saved model-generated evaluator comments for the 400K runs mention literal or domain-specific police-unit terminology, a mistranslation of “đánh động” as “touch,” and pronoun/number alignment. These are LLM-judge observations, not human review. The notebooks do not preserve a complete, consistently traceable set of source/prediction/reference triples for every experiment, so this project does not invent translation examples or claim measured error rates from those comments.

## Local development

Requirements: Node.js 20.9+, npm, Python 3.11+ for the backend. Model inference downloads roughly a 0.2B-parameter checkpoint and needs network access on first load.

```cmd
# Backend
cd backend
python -m venv .venv
call .venv\Scripts\activate.bat
pip install --index-url https://download.pytorch.org/whl/cpu torch==2.6.0
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload

# Frontend, in another terminal
cd frontend
npm ci
copy .env.example .env.local
npm run dev
```

Frontend defaults to `http://localhost:8000`. See [deployment instructions](docs/deployment.md) for local Docker, the deployed Cloud Run API and Vercel frontend, optional Hugging Face Spaces hosting, and Supabase-backed monitoring history.

To run the lightweight backend test suite, install `backend/requirements-test.txt` in the environment and run `python -m pytest -q` from `backend/`. Frontend checks are `npm run lint`, `npm run typecheck`, `npm test`, and `npm run build` from `frontend/`.

## API

- `GET /health/live` and `GET /health/ready`
- `GET /api/v1/models` and `GET /api/v1/experiments`
- `POST /api/v1/translate` with `{ "text": "...", "model_id": "published-vit5-v2.3" }`
- `POST /api/v1/compare` with text and a bounded list of model IDs
- `GET /api/v1/metrics/summary` and `/api/v1/metrics/timeseries`
- `POST /api/v1/feedback`

See the OpenAPI document at `/docs` when the backend is running. Raw text is not stored by default.

## Reproducibility and repository

The notebooks are preserved at repository root and under `DPO/`; run them manually in their original hosted environment and in their documented order. They contain interactive cells and external dataset/model requirements. **Do not run training cells as part of application setup.**

```text
.
├── .github/workflows/ci.yml
├── backend/
│   ├── app/{core,monitoring,schemas,services}/ plus main.py
│   ├── tests/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── requirements-test.txt
├── data/{experiments,models,translation_examples,notebook_extraction_report}.json
├── docs/
│   ├── assets/sft-metric-results.svg
│   └── acceptance-checklist.md, deployment.md, experiment-evidence.md,
│       implementation-plan.md, model-card.md, monitoring.md, repository-audit.md
├── frontend/{app,lib}/
│   ├── package.json / package-lock.json
│   ├── eslint.config.mjs / tsconfig.json / next.config.ts
│   └── Dockerfile
├── DPO/
│   ├── dpo_data_filtered.jsonl
│   └── two original DPO notebooks
├── scripts/{benchmark_inference,evaluate_translations,extract_experiments,validate_project_data}.py
├── supabase/migrations/{202612100001_monitoring,202612110001_monitoring_history}.sql
├── Dockerfile / docker-compose.yml / .gitignore
├── four original SFT notebooks
├── SyntheticDataChatGPT.json
└── README.md
```

## Limitations

- The DPO evaluation and hyperparameters are not reproducible from saved artifacts, so no DPO improvement claim is made.
- Several evaluation outputs do not preserve an exact dataset revision, split fingerprint, or sample count.
- Synthetic data retained counts and contamination checks are incomplete.
- Cloud Run and Vercel deployment are owner-confirmed; a successful production translation and persisted monitoring-history round trip have not been recorded in this repository. Free CPU hosting may have slow cold starts and constrained memory.
- Long inputs are rejected when they exceed configured token limits; they are not silently truncated.
- Translation can lose nuance or mishandle names and domain-specific terminology. Do not submit sensitive or safety-critical text.
- Deployment does not by itself establish production readiness. Review the remaining end-to-end verification, data retention, and operational limitations in [`docs/deployment.md`](docs/deployment.md) and [`docs/monitoring.md`](docs/monitoring.md).

## References

- [VietAI ViT5-base](https://huggingface.co/VietAI/vit5-base)
- [ViT5 Translation v2.3](https://huggingface.co/nguyentran206/vit5-translation-vi2en-v2.3)
- [mix-en-vi-500k dataset](https://huggingface.co/datasets/Eugenememe/mix-en-vi-500k)
- [TRL documentation](https://huggingface.co/docs/trl)
- [DPO paper](https://arxiv.org/abs/2305.18290)
- [SacreBLEU](https://github.com/mjpost/sacrebleu)
