# 2 minute 50 second demo script

## 0:00–0:20 · Introduction

**Say:** “FactoryMind AI is a local-first smart factory simulation. It demonstrates how specialized agents can turn sensor telemetry into explainable maintenance recommendations, while keeping critical actions under human control.”

**Show:** Executive overview and five simulated machines. Point out the dashboard's health and alert counters.

## 0:20–0:45 · Architecture and agents

**Say:** “The React dashboard connects to a FastAPI service over REST and WebSockets. The backend persists sensor readings and agent activity in SQLite. Four separate agents monitor, predict, decide, and coordinate.”

**Show:** Click **AI agent center** and describe the four cards and their separate responsibilities. Point to the collaboration timeline.

## 0:45–1:15 · Live simulation

**Do:** Click **Machine monitoring** → **Start simulation**.

**Say:** “Five synthetic machines publish temperature, vibration, pressure, RPM, power, and efficiency readings. The live badge reflects the WebSocket connection; these are synthetic values, not plant telemetry.”

**Show:** Select `CNC-001`, its recent telemetry chart, and persisted reading history.

## 1:15–1:45 · Trigger detection and prediction

**Do:** Choose **High temperature** → click **Inject anomaly**. Open **Predictive maintenance**.

**Say:** “The threshold monitor reports the injected condition. The predictive agent combines configured rules with recent history and provides the evidence behind its bounded risk index. That index is not a real-world failure probability.”

**Show:** The issue, risk/evidence, recommendation, and local maintenance knowledge reference.

## 1:45–2:10 · Decision and approval

**Do:** Click **Human approvals**. Expand **View all agent reports and exchanged messages**. Click **Reject action** or **Approve simulated action**.

**Say:** “A critical recommendation cannot pass the approval gate on its own. The operator decision and comment are persisted. Approving only changes the local simulation to stopped; there is no physical equipment connection.”

## 2:10–2:30 · Digital twin and NVIDIA options

**Do:** Open **3D digital twin** and click a machine. Optionally click **Export OpenUSD** if `pxr` is installed.

**Say:** “The browser-based Three.js view consumes backend machine health. It is distinct from Omniverse. NIM chat and embedding adapters are opt-in; NeMo is documented as an adapter path, not a running integration.”

## 2:30–2:50 · Close

**Say:** “The prototype demonstrates agent collaboration, explainability, persistence, real-time UI updates, and human-in-the-loop control. Next steps are model validation against real machine data, hardened identity and deployment, and separately validated Omniverse or Isaac Sim integration.”

**Show:** Return to Executive overview; finish with live connection and pending-alert/workflow status.
