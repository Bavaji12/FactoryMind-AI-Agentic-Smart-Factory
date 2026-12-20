# Agent workflow and state transitions

## Normal flow

```mermaid
sequenceDiagram
  participant SIM as Sensor Simulator
  participant MON as Monitoring Agent
  participant PRED as Predictive Intelligence Agent
  participant DEC as Decision-Making Agent
  participant EXEC as Execution / Orchestration Agent
  participant HUMAN as Operator
  participant DB as SQLite
  participant UI as Dashboard + Digital Twin
  SIM->>MON: SensorReading (six values)
  MON->>DB: Save anomaly report + AgentMessage
  MON->>PRED: anomaly report + recent readings
  PRED->>DB: Save risk, evidence, and references
  PRED->>DEC: prediction report
  DEC->>DB: Save prioritized recommendation
  DEC->>EXEC: structured decision report
  EXEC->>DB: Create workflow and correlated messages
  alt Critical action
    EXEC->>HUMAN: AWAITING_APPROVAL request
    HUMAN->>EXEC: Approve or reject with actor/comment
    alt Approved
      EXEC->>DB: Record approval + simulated stop
    else Rejected
      EXEC->>DB: Record rejection; no simulated stop
    end
  else Non-critical recommendation
    EXEC->>DB: Record recommendation; complete workflow
  end
  DB-->>UI: REST refresh and WebSocket event
```

## States

`RECEIVED` → `MONITORING` → `PREDICTING` → `DECISION_PENDING` → `AWAITING_APPROVAL` for critical recommendations. Operator approval moves to `EXECUTED` (simulated state only); rejection moves to `REJECTED`. Non-critical recommendations end at `COMPLETED`. The orchestration persists final states and agent reports; intermediate states are workflow stages, not claimed distributed jobs.

## Policy and explainability

- LOW: continue monitoring.
- MEDIUM: schedule inspection.
- HIGH: recommend controlled slowdown and inspection.
- CRITICAL: request emergency shutdown, always requiring human approval.

Risk score is a bounded rules-based index with visible threshold/history evidence. It is not an empirical failure probability. The dashboard labels the distinction.

## Structured messages

Agent messages persist `message_id`, source/target agent, machine, event type, payload, priority, timestamp, and correlation ID. `GET /api/workflows/{workflow_id}` returns the agent reports, ordered messages, and approval records together.
