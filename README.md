# Live Link: https://factorymind-ai-jbqq.onrender.com/

# FactoryMind AI — Agentic Smart Factory

FactoryMind AI is a local-first smart-factory simulation demonstrating how four specialized software agents can collaborate on sensor monitoring, explainable predictive maintenance, operational decisions, and human-gated workflows. It includes a real FastAPI/SQLite backend, WebSocket telemetry, and a React operations dashboard with an interactive Three.js factory view.

> **Safety and scope:** This is a simulation and internship prototype, not an industrial control system. It is not connected to PLCs or physical equipment. Predictions are rules-based indicators—not calibrated failure probabilities. A critical action is never executed automatically. Approval only records a simulated machine stop in the local database.

## What is implemented

- Five persistent simulated assets: CNC-001, ROBOT-002, CONVEYOR-003, PRESS-004, and ASSEMBLY-005.
- Temperature, vibration, pressure, RPM, power, and efficiency readings; start/stop simulation, manual anomaly injection, reset, and historical readings.
- Four independent Python agent modules with structured hand-offs and persisted execution/message records.
- Configurable thresholds, recent-reading trend checks, transparent 0–100 risk index, maintenance references, alerts, and workflow status.
- SQLite persistence for machines, readings, agent executions/messages, anomalies, predictions, decisions, workflows, alerts, approvals, and maintenance records.
- FastAPI endpoints and `/ws/factory` live updates.
- Responsive eight-section dashboard: executive overview, machine monitoring, agent center, predictive maintenance, alerts, approvals, 3D twin, and settings.
- Human approval and rejection actions; approval is required for critical shutdown recommendations.
- Local document retrieval with deterministic hash-vector similarity; no external vector database required.
- Optional NVIDIA NIM-compatible chat and embedding requests, with explicit configuration and request errors.
- NeMo Agent Toolkit adapter status/integration path; it is **not** claimed as installed or active.
- Optional OpenUSD scene export (requires `usd-core` / `pxr`); no live Omniverse connection is claimed.

## Architecture

```mermaid
flowchart TD
  UI[React + Vite dashboard] <-->|REST + WebSocket| API[FastAPI API]
  API <--> DB[(SQLite / SQLAlchemy)]
  API --> SIM[Factory sensor simulator]
  SIM --> MON[Monitoring Agent]
  MON --> PRED[Predictive Intelligence Agent]
  PRED --> DEC[Decision-Making Agent]
  DEC --> EXEC[Execution & Orchestration Agent]
  EXEC --> HUMAN{Critical action?}
  HUMAN -->|Yes: wait| APPROVE[Human approval / rejection]
  HUMAN -->|No: record recommendation| DONE[Workflow completed]
  APPROVE -->|Approved| SIMSTOP[Simulated action recorded]
  APPROVE -->|Rejected| REJECT[Workflow rejected]
  MON -. structured messages .-> DB
  PRED -. risk + evidence .-> KB[(Local vector knowledge base)]
  API --> TWIN[Browser digital twin + state API]
  TWIN -. optional export .-> USD[OpenUSD scene]
  USD -. user-managed workflow .-> OMNI[NVIDIA Omniverse]
  API -. optional configured request .-> NIM[NVIDIA NIM / Nemotron]
  API -. adapter path only .-> NEMO[NeMo Agent Toolkit]
  PRED -. optional configured embeddings .-> EMB[NVIDIA embedding model]
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/WORKFLOW.md](docs/WORKFLOW.md), and the diagrams in [diagrams/](diagrams/).

## Requirements

- Python 3.11 or newer
- Node.js 20 or newer and npm
- Windows PowerShell, macOS, or Linux
- Optional OpenUSD export: `usd-core` Python package. NVIDIA services are optional and require user-provided credentials.

## Run locally on Windows

Open two PowerShell terminals from the project root.

### 1. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn app.main:app --reload
```

The backend creates `backend/factorymind.db` and safely seeds the five machines on first startup. API docs are at <http://127.0.0.1:8000/docs>.

### 2. Frontend

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open <http://127.0.0.1:5173>. The API and WebSocket default to `127.0.0.1:8000`.

## Public deployment (Render)

The repository includes a Render Blueprint and a Dockerfile for a single-origin deployment (the FastAPI service serves the built React app and API). To publish it, sign in to Render, choose **New → Blueprint**, connect this GitHub repository, and approve the `factorymind-ai` free web service. Render will display the generated `https://…onrender.com` address when the first deployment is ready. Free instances may sleep when idle; this demo's SQLite database is temporary and can reset on restart/deploy.

### Tests and production build

```powershell
cd backend
python -m pytest -q
```

```powershell
cd frontend
npm run build
```

## Configuration

Copy `backend/.env.example` to `backend/.env`. Main settings:

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | SQLAlchemy URL; defaults to local SQLite |
| `SIMULATION_INTERVAL_SECONDS` | Sensor loop cadence, minimum 0.5 seconds |
| `NVIDIA_NIM_BASE_URL` | OpenAI-compatible NIM endpoint; base URL may include `/v1` |
| `NVIDIA_NIM_API_KEY` | Secret used only by the backend; never returned in API status |
| `NVIDIA_NIM_MODEL` | Optional chat model identifier (Nemotron can be selected here) |
| `NVIDIA_EMBEDDING_MODEL` | Optional embedding model identifier |
| `FRONTEND_ORIGIN` | CORS origin for local frontend |

NIM is optional. If unconfigured, monitoring, prediction, workflow logic, local retrieval, and dashboard remain functional. Once a configured NIM request is attempted, failures are reported rather than replaced with a fake success. Frontend settings show only whether a secret exists, not its value. Do not put credentials in `frontend/.env`.

## API overview

The full interactive schema is available at `/docs`.

| Endpoint | Function |
|---|---|
| `GET /api/health` | Backend and database health |
| `GET /api/machines`, `GET /api/machines/{machine_id}` | Asset state and latest reading |
| `GET /api/sensors/history/{machine_id}` | Persisted sensor history |
| `POST /api/simulation/start`, `POST /api/simulation/stop`, `GET /api/simulation/status` | Simulation control |
| `POST /api/simulation/inject-anomaly` | Inject `high_temperature`, `high_vibration`, or `pressure_anomaly` |
| `POST /api/simulation/reset/{machine_id}` | Reset simulation condition |
| `POST /api/agents/analyze/{machine_id}` | Run complete four-agent analysis |
| `GET /api/agents/status`, `/api/agents/logs`, `/api/agents/messages` | Agent and message activity |
| `GET /api/alerts`, `POST /api/alerts/{alert_id}/acknowledge` | Alert triage |
| `GET /api/workflows`, `GET /api/workflows/{workflow_id}` | Workflow details and agent reports |
| `POST /api/workflows/{workflow_id}/approve`, `/reject` | Record human approval decision |
| `GET /api/digital-twin/state`, `POST /api/digital-twin/export` | Twin state and optional USD download |
| `GET /api/analytics/overview`, `GET /api/settings/status` | Dashboard metrics and safe integration status |
| `WS /ws/factory` | Sensor, workflow, alert, and simulation events |

## Example end-to-end demo

1. Start backend and frontend; open **Machine monitoring**.
2. Select `CNC-001`; start the simulation.
3. Inject **High temperature**. A structured sensor reading triggers four agents.
4. Open **AI agent center** to inspect reports and correlated agent messages; open **Predictive maintenance** to inspect the rule evidence and local knowledge references.
5. Open **Human approvals**. Review the critical request and agent reports, then approve or reject it. Approval changes the local simulation machine state only.
6. Open **3D digital twin** to inspect health colors; optionally download an OpenUSD scene if `pxr` is installed.

For the timed recording walkthrough, follow [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md).

## NVIDIA and digital twin integration boundaries

- **NIM / Nemotron:** a configurable HTTP adapter is implemented for chat completions. It is only active when the endpoint and key are configured; no external call is represented as successful unless the actual request succeeds.
- **Embedding models:** configured NIM embeddings use the embeddings endpoint; offline mode uses a deterministic local hash-vector representation.
- **RAG:** bundled maintenance notes are ranked by local vector similarity. The offline implementation is a lightweight prototype, not FAISS or a production vector database.
- **NeMo Agent Toolkit:** an explicit adapter status and integration path are included. The toolkit is not wired into execution and is not claimed to be running.
- **OpenUSD / Omniverse:** scene generation is implemented behind the optional `pxr` dependency. USD can be opened manually in an Omniverse app; there is no live connection or synchronized Omniverse session.
- **Isaac Sim:** not integrated. A robotics simulation path is described in [docs/NVIDIA_TECHNOLOGY_MAPPING.md](docs/NVIDIA_TECHNOLOGY_MAPPING.md).

## Screenshots

No screenshots are committed yet. Capture the running dashboard and add them to this section for a submission or portfolio release.

## Limitations and future improvements

- Thresholds and synthetic sensor profiles are demonstration values; validate against equipment manuals and site safety procedures before any real-world use.
- Replace simple rules with validated, machine-specific models and perform calibration, drift checks, and operational validation.
- Add authentication/authorization, audit retention policy, database migrations, and deployment hardening before exposing any endpoint beyond localhost.
- Replace the lightweight local vector search with a managed/vector database and evaluate retrieval quality.
- Implement the NeMo Agent Toolkit adapter against a selected supported release; add instrumented agent evaluation.
- Add an Omniverse/Isaac Sim project and validate its USD, asset, and robotics workflows separately.
- Add configurable alert policies, user/role attribution, and real integration/browser tests.
