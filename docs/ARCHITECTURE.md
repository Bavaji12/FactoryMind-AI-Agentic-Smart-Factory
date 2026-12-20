# Architecture

## Runtime boundaries

The Vite frontend talks to FastAPI via REST for commands and queries, and `/ws/factory` for live sensor/workflow events. FastAPI owns simulation, agent orchestration, SQLite persistence, and digital-twin state. No frontend secret or physical-control integration exists.

```mermaid
flowchart LR
  subgraph Browser
    DASH[React dashboard]
    VIZ[Three.js digital twin]
  end
  subgraph Backend
    API[FastAPI]
    SIM[Sensor simulation]
    BUS[Structured message/workflow coordinator]
    AGENTS[Four isolated Python agents]
    DB[(SQLAlchemy + SQLite)]
    KB[Local vector retrieval]
    ADAPTERS[NIM / embedding adapters]
  end
  USD[Optional OpenUSD export]
  OMNI[Omniverse opened by operator]
  DASH <-->|REST / WebSocket| API
  VIZ <-->|twin state| API
  API <--> DB
  SIM --> BUS --> AGENTS
  AGENTS --> KB
  AGENTS -. optional inference .-> ADAPTERS
  API --> USD -. manual file workflow .-> OMNI
```

## Modules

- `backend/app/agents/`: monitoring, predictive, decision, and execution/orchestration logic with independent structured inputs/outputs.
- `backend/app/orchestration/`: sequential agent coordination, message persistence, workflow state, and serialization.
- `backend/app/simulation/`: seeded machine identities, sensor profiles, and controllable anomaly injection.
- `backend/app/models.py`: SQLAlchemy records for assets, readings, all agent stages, workflow messages, alerts, approvals, and maintenance recommendations.
- `backend/app/ai/`: NIM chat, Nemotron wrapper, embedding service, and an explicitly inactive NeMo toolkit adapter.
- `backend/app/digital_twin/`: API state mapping and optional OpenUSD exporter.
- `frontend/src/`: dashboard, API transport, live connection, page views, charts, and browser 3D scene.

## Persistence

Tables are created at application startup for local development. Seed data uses stable machine IDs and checks before inserting. Workflows, messages, sensor samples, execution records, predictions, decisions, alerts, and approval history are persisted. Production deployments should replace `create_all` with migrations and a managed database.

## Decision safety

The decision agent produces recommendations only. Critical decisions enter `AWAITING_APPROVAL`; the API rejects approval/rejection calls against non-pending workflows. An approved shutdown changes only the simulation's persisted status and creates a maintenance record. There are no PLC, robot, or machine-control clients.

## NVIDIA and Omniverse boundary

NIM/Nemotron and NIM embeddings are opt-in HTTP calls. Missing credentials use local logic. NeMo Agent Toolkit is an extension seam only. Browser Three.js rendering is distinct from Omniverse; USD export requires OpenUSD Python bindings and is not an Omniverse live link.
