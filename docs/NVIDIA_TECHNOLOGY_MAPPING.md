# NVIDIA technology mapping

| Technology | Prototype status | What is present | What is not claimed |
|---|---|---|---|
| NVIDIA NIM | Optional adapter implemented | Configurable OpenAI-compatible chat and embeddings HTTP requests; key/model from backend environment; timeout/error handling | No service is contacted unless configured; no live service was tested as part of this local build |
| NVIDIA Nemotron | Optional model selection | Set `NVIDIA_NIM_MODEL` to a compatible Nemotron model for the NIM chat adapter | No model output is fabricated when unconfigured |
| NVIDIA NeMo Agent Toolkit | Adapter path documented | `NeMoAgentToolkitAdapter` exposes explicit inactive status and an integration path | The NeMo package is not installed or used for orchestration |
| NVIDIA Embedding Models | Optional endpoint plus offline fallback | NIM embeddings endpoint when configured; deterministic local hash-vector fallback otherwise | Offline vectors are not NVIDIA embeddings |
| RAG | Local implementation | Bundled manual snippets ranked with local hash-vector similarity | No FAISS dependency or production vector database |
| OpenUSD | Optional generator implemented | `POST /api/digital-twin/export` creates a basic scene when `pxr` is installed | The app does not open or synchronize an Omniverse session |
| Omniverse | Manual workflow | Export USD and open/import it in a compatible Omniverse workflow | No configured live connection |
| Isaac Sim | Future integration | Natural extension point: simulate robotic arms, conveyors, and workcells, then publish synthetic telemetry into the API | No Isaac Sim runtime, assets, or simulator connection is included |

## NIM setup

Set `NVIDIA_NIM_BASE_URL`, `NVIDIA_NIM_API_KEY`, and `NVIDIA_NIM_MODEL` in `backend/.env`. The adapter accepts either a host base URL or one already ending in `/v1`. It sends actual HTTP requests and raises an explicit error on network or response failures. The dashboard exposes only configured/not-configured status.

## NeMo integration path

Choose and pin a supported NeMo Agent Toolkit release. Replace the adapter status-only seam with toolkit-supported workflow registration, tool bindings for sensor history/maintenance retrieval, agent evaluation, and observability hooks. Preserve the existing structured message and human-approval boundaries; do not describe the current custom coordinator as NeMo.

## USD workflow

Install the OpenUSD Python package appropriate for the target runtime, start the backend, then use **3D digital twin → Export OpenUSD**. If `pxr` is unavailable the API returns HTTP 503 with an explicit explanation. Open the downloaded `.usda` in an Omniverse application to inspect it. The basic scene is a visualization scaffold, not a validated engineering twin.
