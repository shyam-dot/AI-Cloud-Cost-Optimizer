# CloudTrim

A cloud-neutral, ML-driven cost optimization platform: usage data → ML
analysis → optimization engine → savings recommendations → local LLM
explanation → React dashboard.

Status: **All 7 phases complete.** Project setup → data processing/cost
analytics → forecasting/anomaly detection → optimization/savings engine →
dashboard/simulator → Ollama/Qwen AI layer → testing/Docker/documentation.
See "Build phases" at the bottom for what each one delivered.

## Project structure

```
ai-cloud-cost-optimizer/
├── backend/
│   ├── app/
│   │   ├── api/        Route handlers (data, analytics, forecast, anomalies,
│   │   │               recommendations, simulator, ai, models)
│   │   ├── models/     SQLAlchemy ORM models
│   │   ├── schemas/    Pydantic schemas
│   │   ├── services/   Business logic (analytics, optimization, pricing,
│   │   │               forecasting/anomaly loading, simulator, LLM)
│   │   ├── ml/         Forecasting (XGBoost) + anomaly detection (Isolation Forest)
│   │   │   └── artifacts/  Trained models + metrics.json (generated, gitignored)
│   │   └── main.py
│   ├── data/           app.db (generated, gitignored)
│   ├── tests/          pytest — 57 tests
│   ├── Dockerfile
│   └── entrypoint.sh   First-run bootstrap (generate → seed → train) then serve
├── frontend/           React + TypeScript + Vite + Tailwind + shadcn/ui
│   ├── src/
│   │   ├── pages/       One page per route
│   │   ├── components/  Shared UI + shadcn primitives (src/components/ui)
│   │   └── lib/         API client, formatting, chart color assignment
│   ├── Dockerfile
│   └── nginx.conf       Production SPA + /api reverse-proxy config
├── data/               Synthetic dataset + Azure-like pricing catalog
├── scripts/            Dataset generation, DB seeding, model training
├── .dockerignore       Root-level (both Dockerfiles build with repo root as context)
└── docker-compose.yml
```

## Backend

```bash
cd backend
python -m venv venv
./venv/Scripts/activate        # Windows
pip install -r requirements.txt

# generate synthetic data + seed the database (from repo root)
python ../scripts/generate_dataset.py
python ../scripts/seed_database.py

# train the forecasting + anomaly detection models (from repo root)
python ../scripts/train_models.py

# run the API
python -m uvicorn app.main:app --reload --port 8020
```

API docs: http://localhost:8020/docs

Implemented endpoints so far:
- `GET /health`
- `GET /data/summary` — dataset-wide totals
- `GET /data/records` — paginated raw usage records
- `POST /data/upload?mode=append|replace` — upload a billing CSV. Columns
  are normalized to the canonical schema (see "Data schema" below) before
  validation, so common alternate headers (e.g. `network_in_gb` instead of
  `network_in`) don't need to be renamed by hand; pandas then coerces types
  and rejects bad rows
- `GET /analytics/trend?granularity=daily|weekly|monthly` — cost over time
- `GET /analytics/breakdown?dimension=service|region|resource_type|cloud_provider|instance_type`
- `GET /analytics/top-resources?limit=N` — most expensive resources with
  average CPU/memory utilization
- `GET /forecast?horizon_days=N` — XGBoost daily-total-cost forecast (actual
  history + recursive N-day-ahead forecast with a residual-based confidence
  band), plus holdout MAE/RMSE/MAPE
- `GET /anomalies?limit=N` — Isolation Forest anomaly detection over
  per-resource z-scored features (cost, CPU, memory, network, requests),
  returned with expected cost, deviation %, and severity
- `GET /models/metrics` — stored training metrics for both ML models
- `GET /recommendations?action=&limit=N` — rule-based optimization engine:
  per-resource idle/underutilized/excessive-storage detection against the
  local pricing catalog, returning current vs. optimized monthly cost,
  monthly/annual savings, confidence, and a plain-language reason for each
  recommendation, plus a fleet-wide savings summary
- `GET /simulator/scenarios` — available what-if scenario definitions
  (id, label, description, adjustable params with min/max/default), so the
  frontend renders scenario controls without hardcoding them
- `GET /simulator/run?scenario=&percent=&count=` — runs a what-if scenario
  against the same optimization engine and pricing catalog, returning fleet
  current/optimized monthly cost, monthly/annual savings, and % reduction
- `GET /ai/status` — whether Ollama is reachable right now, plus the
  configured model/base URL
- `POST /ai/chat` — `{question}` → a grounded answer from the local LLM. The
  backend assembles a JSON context (dataset summary, cost trend, cost by
  service, optimization summary, top recommendations, top anomalies,
  30-day forecast total) and — if the question mentions a resource like
  "VM-17" or "storage 5" — that specific resource's real stats and
  recommendation, matched by numeric ID segment. The LLM is instructed to
  answer using only that context and say so if a fact isn't in it; the
  response includes the exact context used, for transparency.
- `POST /ai/explain/{resource_id}` — the same grounding approach, scoped to
  one resource's recommendation, for the Recommendations page's "Explain
  with AI" button

`/ai/chat` and `/ai/explain` return `503` with a clear message if Ollama
isn't running (or the model isn't pulled) — the rest of the app is
unaffected either way. Likewise, `/forecast` and `/anomalies` return `503`
with a clear message if `scripts/train_models.py` hasn't been run yet.
`/recommendations` needs no trained model — it's pure rules over the
ingested data and `data/pricing.json`.

Run `python -m pytest` from `backend/` (57 tests) to exercise the analytics,
CSV-validation, ML (forecasting/anomaly-detection), pricing-lookup,
optimization-engine, simulator, and AI-context/resource-matching logic —
all of it runs against synthetic in-memory data with Ollama calls mocked
(`unittest.mock`), so the suite needs neither the real dataset seeded nor
Ollama actually running.

## Frontend

```bash
cd frontend
npm install
npm run dev
```

App: http://localhost:5173 (proxies `/api/*` to the backend on port 8020).

Pages `/dashboard`, `/cost-analysis`, `/forecast`, `/anomalies`,
`/recommendations`, `/simulator`, `/ai-assistant`, `/settings` are routed and
all render real backend data — every phase's page is now implemented.

- **Dashboard** — stat cards (total cost, 30-day forecasted cost, anomalies
  detected, potential monthly savings), a daily cost trend chart, a
  cost-by-service/region breakdown (tab switcher), a 30-day forecast chart, a
  recent-anomalies list, a top-recommendations list, and a top-5 expensive
  resources table.
- **Cost Analysis** — cost trend with a daily/weekly/monthly selector, cost
  breakdown by service/region/resource type, and a top-10 resources table
  with a derived utilization badge (Idle / Underutilized / Healthy, based on
  average CPU — a display heuristic only, distinct from the Phase 4
  optimization engine's own thresholds).
- **Forecast** — horizon selector (7/14/30/60 days), holdout MAE/RMSE/MAPE
  stat tiles, and an actual-vs-forecast chart with a confidence band.
- **Anomalies** — flagged-count/critical-count/contamination-rate stat
  tiles, an anomalies-over-time bar chart, and a paginated table of flagged
  resource-days with severity badges.
- **Recommendations** — potential monthly/annual savings and recommendation-
  count stat tiles, a savings-by-action breakdown chart, an action-type
  filter, and a paginated table (resource, current → recommended
  configuration, utilization, action, current/optimized cost, savings,
  confidence — hover a row for the full reason).
- **Simulator** — a tabbed what-if tool with four backend-driven scenarios
  (reduce VM capacity by X%, remove idle resources, downsize N VMs, apply
  every recommendation). Sliders commit on release (not on every drag tick)
  to avoid hammering the API; results show current/optimized monthly cost,
  monthly + annual savings, % reduction, and a current-vs-optimized bar
  comparison.
- **AI Assistant** — a chat UI over `/ai/chat`. Shows a live Ollama
  availability badge (polled every 30s), suggested example questions from
  the spec, and a collapsible "Data used" panel under each answer showing
  the exact backend-computed JSON context the model was given.
- **Settings** — drag-and-drop CSV upload (append or replace), with
  server-side schema validation surfaced in the UI.

The Recommendations table has an "Explain with AI" button per row (opens a
dialog calling `/ai/explain/{resource_id}`). Every page that depends on a
trained model or Ollama shows a clear notice (rather than erroring) if the
artifacts/model aren't present — e.g. "model not trained yet — run
`python scripts/train_models.py`", or "could not reach Ollama at ...".

Charts use a validated colorblind-safe categorical palette (see
`frontend/src/index.css` chart tokens) checked with the data-viz skill's
`validate_palette.js`. The app defaults to the dark theme.

Run `npm test` from `frontend/` (Vitest + React Testing Library, 25 tests)
to exercise formatting utilities, the categorical chart-color assigner,
API error-message extraction, and the status/action badge components
(threshold boundaries for Idle/Underutilized/Healthy, severity labels,
action labels).

## Optimization engine

`backend/app/services/optimization_service.py` is a deterministic, rule-based
engine — no ML, no LLM, every number traceable back to the ingested data and
`data/pricing.json` (so a future "explain with AI" feature only ever narrates
real numbers, never invents them):

- Aggregates each resource's average CPU/memory/requests and cost over its
  full observed history.
- **VMs**: below 5% CPU and 10% memory → "stop idle resource" (100% savings);
  below 30% CPU and 40% memory → "rightsize" to the next cheaper instance in
  the same compute category (`app/services/pricing_service.py` walks
  `pricing.json`'s compute list); already the smallest tier → no
  recommendation (nothing cheaper exists).
- **Storage**: near-zero requests/day → "delete unused storage"; low
  activity → "downgrade tier" (Premium SSD → Standard SSD → Standard HDD,
  Blob Hot → Cool → Archive).
- **Databases**: idle → "pause idle database"; underutilized → "downgrade
  tier" (SQL Premium → Standard → Basic; Cosmos DB has no cheaper tier in the
  catalog, so it's skipped).
- Confidence is a simple, explainable function of how far utilization is
  below the threshold — not a trained model.

Run on the seeded demo dataset, this currently finds ~32 recommendations
worth roughly ₹3.15L/month (₹37.8L/year) in potential savings.

## AI layer (Ollama + Qwen)

`backend/app/services/llm_service.py` never lets the model invent a number.
The flow for every question is: **backend computes facts → facts go into
the prompt as JSON → the model is instructed to only narrate those facts**.
It reuses the exact same analytics/optimization/forecast/anomaly services
as the rest of the app, so an AI answer can never disagree with what the
dashboard shows.

Setup (optional — the app works fully without it):

```bash
# install Ollama, then:
ollama pull qwen2.5:7b
ollama serve   # or just launch the Ollama app
```

Config lives in `backend/app/config.py` (`ollama_base_url`,
`ollama_model` — override via env vars `OLLAMA_BASE_URL` / `OLLAMA_MODEL`
if you use a different model or a remote Ollama host).

## Docker

### Security and deployment boundary

CloudTrim is a local, single-user development tool. It does not implement
user authentication or authorization, so do not expose the API directly to
the public internet or use it for shared tenants. Docker Compose binds both
the API (`8020`) and UI (`5173`) to loopback. For a shared deployment, put an
authenticated, TLS-terminating reverse proxy in front of the app and scope
access to trusted users before making it reachable outside the host.

CSV uploads are limited to 10 MiB and 100,000 rows and validate finite,
non-negative usage values before database writes. The API returns common
browser security headers, limits CORS to the local UI and required methods,
and the frontend nginx server adds a Content Security Policy. Set trusted
origins explicitly with `CORS_ORIGINS` when changing the local UI origin.

Run `npm audit` from `frontend/` and `pip-audit -r backend/requirements.txt`
to check third-party dependencies. The repository's JavaScript lockfile is
kept current; keep Python pins current as part of deployment maintenance.

```bash
docker compose up --build
```

For optional Ollama integration, copy `.env.example` to `.env` and adjust the
model or host URL before starting the stack.

The Compose file builds both images from the repository root, binds the UI to
`http://localhost:5173` and the API to `http://localhost:8020`, and waits for
the backend health check before starting nginx. The first backend start
generates demo data, seeds SQLite and trains the forecast/anomaly models.
Persistent named volumes keep the database, dataset and trained artifacts
between restarts. Stop the containers with `docker compose down`; add
`--volumes` only when you intentionally want to erase that local demo state.
Set `OLLAMA_BASE_URL` and `OLLAMA_MODEL` in a root `.env` file to configure
the optional AI service.

### Postman API collection

Import [`postman/CloudTrim.postman_collection.json`](postman/CloudTrim.postman_collection.json)
and [`postman/CloudTrim Local.postman_environment.json`](postman/CloudTrim%20Local.postman_environment.json)
into Postman, then select the **CloudTrim Local** environment. Start the API
with Docker Compose or run FastAPI locally first. The collection covers health,
dataset upload and reads, analytics, forecasting, anomalies, recommendations,
simulator scenarios, and the optional Ollama endpoints. The upload request
uses append mode; select `postman/fixtures/sample_usage.csv` for its file field.
Running it again adds another sample row. Forecast/anomaly and AI requests may
return `503` until their model artifacts or Ollama are available.

This builds and runs both containers:
- **backend** (`backend/Dockerfile`) — on first start, `entrypoint.sh`
  generates the synthetic dataset, seeds the database, and trains both ML
  models if they aren't already present (e.g. restored from a volume), then
  serves the API on `:8020`. Named volumes (`backend_data`, `ml_artifacts`,
  `dataset`) persist all of that across restarts.
- **frontend** (`frontend/Dockerfile`) — a multi-stage build (Node to build
  the static bundle, then nginx to serve it) on `:5173`. `frontend/nginx.conf`
  reverse-proxies `/api/*` to the backend container, mirroring what the Vite
  dev proxy does locally, so the frontend code needs no environment-specific
  base URL.

Ollama runs on your host machine, not in this compose stack — the backend
container reaches it via `host.docker.internal` (works out of the box on
Docker Desktop for Mac/Windows; `extra_hosts` in `docker-compose.yml` makes
it resolve on Linux too). Override with an `OLLAMA_BASE_URL` env var if
Ollama lives elsewhere. Everything else works normally if Ollama isn't
running.

Both Dockerfiles build with the **repository root** as context (not their
own directory), so they can copy the sibling `data/` and `scripts/`
directories — the root-level `.dockerignore` is the one Docker actually
reads (a `.dockerignore` inside `backend/` or `frontend/` would be silently
ignored, since Docker only looks in the context root).

> Docker is not installed in this environment, so the images could not be
> built or launched here. Run `docker compose up --build` on a machine with
> Docker Desktop or Docker Engine to verify container startup end to end.

## Data

- `data/pricing.json` — local Azure-like pricing catalog (compute, storage,
  network, database, region multipliers).
- `data/cloud_usage_dataset.csv` — 14,400 synthetic daily usage/cost records
  across 160 resources over 90 days, generated by
  `scripts/generate_dataset.py`. Behavior mix: normal, underutilized, idle,
  cost-increasing and spike-anomaly resources, so later ML phases have real
  signal to detect.

### Data schema

Every usage record — whether generated synthetically, seeded from the CSV
above, or uploaded by a user via `/data/upload` — is normalized to this
canonical internal schema (defined in
`backend/app/services/data_processing.py`, `REQUIRED_COLUMNS`) before it's
stored or used by any service:

| Column | Type | Meaning |
|---|---|---|
| `timestamp` | date | Day the usage occurred |
| `cloud_provider` | string | e.g. `azure` |
| `region` | string | e.g. `eastus` |
| `service` | string | e.g. `Virtual Machines`, `Blob Storage` |
| `resource_id` | string | Unique resource identifier |
| `resource_type` | string | `vm`, `storage`, or `database` |
| `instance_type` | string | e.g. `D2s_v5`, `Premium_SSD` |
| `cpu_utilization` | number | % |
| `memory_utilization` | number | % |
| `network_in` | number | GB transferred in |
| `network_out` | number | GB transferred out |
| `storage_used` | number | GB provisioned/used |
| `running_hours` | number | Hours the resource ran that day |
| `request_count` | integer | Requests that day |
| `cost` | number | Cost for that day, in the pricing catalog's currency |

**Uploaded CSVs don't have to match these column names exactly.** A small,
extensible alias table (`COLUMN_ALIASES` in the same file) normalizes
common alternate headers before validation, so exports that spell out
units don't need to be renamed by hand:

| Accepted alias | Normalized to |
|---|---|
| `network_in_gb` | `network_in` |
| `network_out_gb` | `network_out` |
| `storage_used_gb` | `storage_used` |

Alias matching is case- and whitespace-insensitive. If a CSV somehow has
both a canonical column and its alias (e.g. both `network_in` and
`network_in_gb`), the canonical column wins and the alias is ignored,
rather than silently overwriting it. Add new aliases to `COLUMN_ALIASES`
as other export formats come up.

## Build phases

1. **Project setup, dataset, database, basic FastAPI + React** ✅
2. **Data processing + cost analytics** ✅
3. **Forecasting + anomaly detection** ✅
4. **Optimization + savings engine** ✅
5. **Dashboard + simulator** ✅
6. **Ollama/Qwen AI layer** ✅
7. **Testing, Docker and documentation** ✅
