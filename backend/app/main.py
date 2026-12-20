import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone

import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.ai.nemo_adapter import NeMoAgentToolkitAdapter
from app.ai.nim_client import NIMClient
from app.config import settings
from app.database import Base, SessionLocal, engine, get_db
from app.digital_twin.twin_service import build_twin_state
from app.digital_twin.usd_generator import generate_factory_usd
from app.models import (
    AgentExecution, AgentMessage, Alert, Approval, Machine, MaintenanceRecord,
    SensorReading, Workflow,
)
from app.orchestration.orchestrator import FactoryOrchestrator, workflow_to_dict
from app.schemas import AnomalyRequest, ApprovalRequest
from app.services.knowledge_base import MaintenanceKnowledgeBase
from app.simulation.factory_simulator import MACHINES, FactorySimulator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("factorymind")
simulator = FactorySimulator()
knowledge_base = MaintenanceKnowledgeBase(settings.data_dir / "knowledge")
orchestrator = FactoryOrchestrator(knowledge_base)
nim_client = NIMClient()
nemo_adapter = NeMoAgentToolkitAdapter()


class ConnectionManager:
    def __init__(self):
        self.active: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active.add(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active.discard(websocket)

    async def broadcast(self, event: dict):
        stale = []
        for connection in tuple(self.active):
            try:
                await connection.send_json(event)
            except (WebSocketDisconnect, RuntimeError):
                stale.append(connection)
        for connection in stale:
            self.disconnect(connection)


manager = ConnectionManager()
simulation_task: asyncio.Task | None = None
active_anomalies: set[str] = set()


def should_dispatch_anomaly(machine_id: str, reading: dict) -> bool:
    anomalous = reading["temperature"] >= 85 or reading["vibration"] >= 7 or not 4 <= reading["pressure"] <= 8.5
    if anomalous:
        if machine_id in active_anomalies:
            return False
        active_anomalies.add(machine_id)
        return True
    active_anomalies.discard(machine_id)
    return False


def initialize_database() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        for machine_id, details in MACHINES.items():
            if db.get(Machine, machine_id) is None:
                db.add(Machine(id=machine_id, machine_type=details[0]))
        db.commit()
        for machine_id in MACHINES:
            exists = db.scalar(select(SensorReading.id).where(SensorReading.machine_id == machine_id).limit(1))
            if not exists:
                readings = simulator.reading(machine_id)
                db.add(SensorReading(machine_id=machine_id, **readings))
        db.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield
    global simulation_task
    if simulation_task and not simulation_task.done():
        simulation_task.cancel()


app = FastAPI(title="FactoryMind AI API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def reading_dict(reading: SensorReading | None) -> dict | None:
    if not reading:
        return None
    return {
        "temperature": reading.temperature, "vibration": reading.vibration,
        "pressure": reading.pressure, "rpm": reading.rpm,
        "power_kw": reading.power_kw, "efficiency": reading.efficiency,
        "timestamp": reading.timestamp.isoformat(),
    }


def machine_dict(db: Session, machine: Machine) -> dict:
    latest = db.scalar(
        select(SensorReading).where(SensorReading.machine_id == machine.id)
        .order_by(SensorReading.timestamp.desc()).limit(1)
    )
    return {
        "id": machine.id, "machine_type": machine.machine_type,
        "operational_status": machine.operational_status,
        "health_score": machine.health_score,
        "latest_reading": reading_dict(latest),
    }


async def simulation_loop():
    while True:
        with SessionLocal() as db:
            events = []
            for machine_id in MACHINES:
                machine = db.get(Machine, machine_id)
                if machine.operational_status == "STOPPED":
                    continue
                reading = simulator.reading(machine_id)
                db.add(SensorReading(machine_id=machine_id, **reading))
                events.append({"type": "sensor_reading", "machine_id": machine_id, "reading": reading})
            db.commit()
            for event in events:
                await manager.broadcast(event)
                reading = event["reading"]
                if should_dispatch_anomaly(event["machine_id"], reading):
                    try:
                        result = orchestrator.analyze(db, event["machine_id"])
                        await manager.broadcast({"type": "workflow_update", "workflow": result})
                    except (KeyError, ValueError):
                        logger.exception("Automatic anomaly workflow failed for %s", event["machine_id"])
                elif not is_anomalous:
                    active_anomalies.discard(event["machine_id"])
        await asyncio.sleep(settings.simulation_interval_seconds)


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    db.execute(select(Machine.id).limit(1))
    return {"status": "ok", "database": "connected", "service": "FactoryMind AI API"}


@app.get("/api/machines")
def list_machines(db: Session = Depends(get_db)):
    return [machine_dict(db, machine) for machine in db.scalars(select(Machine).order_by(Machine.id)).all()]


@app.get("/api/machines/{machine_id}")
def get_machine(machine_id: str, db: Session = Depends(get_db)):
    machine = db.get(Machine, machine_id)
    if not machine:
        raise HTTPException(404, "Machine not found")
    return machine_dict(db, machine)


@app.get("/api/sensors/history/{machine_id}")
def sensor_history(machine_id: str, limit: int = 100, db: Session = Depends(get_db)):
    if not db.get(Machine, machine_id):
        raise HTTPException(404, "Machine not found")
    limit = min(1000, max(1, limit))
    rows = db.scalars(
        select(SensorReading).where(SensorReading.machine_id == machine_id)
        .order_by(SensorReading.timestamp.desc()).limit(limit)
    ).all()
    return [dict(id=row.id, machine_id=row.machine_id, **reading_dict(row)) for row in reversed(rows)]


@app.post("/api/simulation/start")
async def start_simulation():
    global simulation_task
    if simulation_task and not simulation_task.done():
        return {"running": True, "message": "Simulation is already running"}
    simulation_task = asyncio.create_task(simulation_loop())
    await manager.broadcast({"type": "simulation_status", "running": True})
    return {"running": True, "message": "Simulation started"}


@app.post("/api/simulation/stop")
async def stop_simulation():
    global simulation_task
    if simulation_task and not simulation_task.done():
        simulation_task.cancel()
        try:
            await simulation_task
        except asyncio.CancelledError:
            pass
    simulation_task = None
    await manager.broadcast({"type": "simulation_status", "running": False})
    return {"running": False, "message": "Simulation stopped"}


@app.get("/api/simulation/status")
def simulation_status():
    return {"running": bool(simulation_task and not simulation_task.done())}


@app.post("/api/simulation/inject-anomaly")
async def inject_anomaly(request: AnomalyRequest, db: Session = Depends(get_db)):
    machine = db.get(Machine, request.machine_id)
    if not machine:
        raise HTTPException(404, "Machine not found")
    simulator.inject(request.machine_id, request.anomaly_type)
    active_anomalies.add(request.machine_id)
    reading = simulator.reading(request.machine_id)
    db.add(SensorReading(machine_id=request.machine_id, **reading))
    db.commit()
    await manager.broadcast({"type": "sensor_reading", "machine_id": request.machine_id, "reading": reading})
    result = orchestrator.analyze(db, request.machine_id)
    await manager.broadcast({"type": "workflow_update", "workflow": result})
    return {"reading": reading, "workflow": result}


@app.post("/api/simulation/reset/{machine_id}")
async def reset_machine(machine_id: str, db: Session = Depends(get_db)):
    machine = db.get(Machine, machine_id)
    if not machine:
        raise HTTPException(404, "Machine not found")
    simulator.reset(machine_id)
    active_anomalies.discard(machine_id)
    if machine.operational_status == "STOPPED":
        machine.operational_status = "RUNNING"
    machine.health_score = 100
    reading = simulator.reading(machine_id)
    db.add(SensorReading(machine_id=machine_id, **reading))
    db.commit()
    await manager.broadcast({"type": "machine_reset", "machine_id": machine_id})
    return machine_dict(db, machine)


@app.post("/api/agents/analyze/{machine_id}")
async def analyze_machine(machine_id: str, db: Session = Depends(get_db)):
    try:
        result = orchestrator.analyze(db, machine_id)
    except KeyError:
        raise HTTPException(404, "Machine not found")
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    await manager.broadcast({"type": "workflow_update", "workflow": result})
    return result


@app.get("/api/agents/status")
def agents_status():
    status = "RUNNING" if simulation_task and not simulation_task.done() else "IDLE"
    return {"agents": [
        {"name": "MonitoringAgent", "status": status, "responsibility": "Sensor threshold monitoring"},
        {"name": "PredictiveIntelligenceAgent", "status": status, "responsibility": "Explainable risk analysis"},
        {"name": "DecisionMakingAgent", "status": status, "responsibility": "Industrial decision policy"},
        {"name": "ExecutionOrchestrationAgent", "status": status, "responsibility": "Workflow and approval gating"},
    ]}


@app.get("/api/agents/logs")
def agent_logs(limit: int = 100, db: Session = Depends(get_db)):
    rows = db.scalars(select(AgentExecution).order_by(AgentExecution.created_at.desc()).limit(min(max(limit, 1), 500))).all()
    return [
        {"id": item.id, "workflow_id": item.workflow_id, "agent": item.agent, "status": item.status,
         "duration_ms": item.duration_ms, "output": item.output, "created_at": item.created_at.isoformat()}
        for item in rows
    ]


@app.get("/api/agents/messages")
def agent_messages(limit: int = 100, db: Session = Depends(get_db)):
    rows = db.scalars(select(AgentMessage).order_by(AgentMessage.timestamp.desc()).limit(min(max(limit, 1), 500))).all()
    return [
        {"message_id": item.id, "workflow_id": item.workflow_id, "source_agent": item.source_agent,
         "target_agent": item.target_agent, "machine_id": item.machine_id, "event_type": item.event_type,
         "priority": item.priority, "payload": item.payload, "timestamp": item.timestamp.isoformat(),
         "correlation_id": item.correlation_id}
        for item in rows
    ]


@app.get("/api/alerts")
def list_alerts(db: Session = Depends(get_db)):
    return [
        {"id": item.id, "workflow_id": item.workflow_id, "machine_id": item.machine_id,
         "severity": item.severity, "title": item.title, "explanation": item.explanation,
         "acknowledged": item.acknowledged, "created_at": item.created_at.isoformat()}
        for item in db.scalars(select(Alert).order_by(Alert.created_at.desc()).limit(200)).all()
    ]


@app.post("/api/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(alert_id: str, db: Session = Depends(get_db)):
    alert = db.get(Alert, alert_id)
    if not alert:
        raise HTTPException(404, "Alert not found")
    alert.acknowledged = True
    db.commit()
    await manager.broadcast({"type": "alert_acknowledged", "alert_id": alert_id})
    return {"id": alert_id, "acknowledged": True}


@app.get("/api/workflows")
def list_workflows(db: Session = Depends(get_db)):
    workflows = db.scalars(select(Workflow).options(selectinload(Workflow.messages), selectinload(Workflow.approvals)).order_by(Workflow.created_at.desc()).limit(100)).all()
    return [workflow_to_dict(item) for item in workflows]


@app.get("/api/workflows/{workflow_id}")
def get_workflow(workflow_id: str, db: Session = Depends(get_db)):
    workflow = db.scalar(select(Workflow).options(selectinload(Workflow.messages), selectinload(Workflow.approvals)).where(Workflow.id == workflow_id))
    if not workflow:
        raise HTTPException(404, "Workflow not found")
    return workflow_to_dict(workflow)


def update_approval(db: Session, workflow_id: str, request: ApprovalRequest, approved: bool) -> dict:
    workflow = db.get(Workflow, workflow_id)
    if not workflow:
        raise HTTPException(404, "Workflow not found")
    if workflow.state != "AWAITING_APPROVAL" or not workflow.requires_human_approval:
        raise HTTPException(409, "Workflow is not awaiting human approval")
    db.add(Approval(workflow_id=workflow_id, approved=approved, actor=request.actor, comment=request.comment))
    machine = db.get(Machine, workflow.machine_id)
    if approved:
        workflow.state = "EXECUTED"
        # This is a local simulation state change only; there is no connection to physical equipment.
        machine.operational_status = "STOPPED"
        db.add(MaintenanceRecord(machine_id=machine.id, workflow_id=workflow.id, action=workflow.decision, status="SIMULATED_ACTION_APPROVED"))
    else:
        workflow.state = "REJECTED"
    db.commit()
    db.refresh(workflow)
    return workflow_to_dict(workflow)


@app.post("/api/workflows/{workflow_id}/approve")
async def approve_workflow(workflow_id: str, request: ApprovalRequest, db: Session = Depends(get_db)):
    result = update_approval(db, workflow_id, request, True)
    await manager.broadcast({"type": "workflow_update", "workflow": result})
    return result


@app.post("/api/workflows/{workflow_id}/reject")
async def reject_workflow(workflow_id: str, request: ApprovalRequest, db: Session = Depends(get_db)):
    result = update_approval(db, workflow_id, request, False)
    await manager.broadcast({"type": "workflow_update", "workflow": result})
    return result


@app.get("/api/digital-twin/state")
def digital_twin_state(db: Session = Depends(get_db)):
    machines = [machine_dict(db, item) for item in db.scalars(select(Machine).order_by(Machine.id)).all()]
    return build_twin_state(machines)


@app.post("/api/digital-twin/export")
def export_digital_twin():
    output = settings.data_dir.parent / "exports" / "factorymind.usda"
    try:
        output = generate_factory_usd(output)
    except RuntimeError as exc:
        raise HTTPException(503, str(exc))
    return FileResponse(output, media_type="model/vnd.usd", filename="factorymind.usda")


@app.get("/api/analytics/overview")
def analytics_overview(db: Session = Depends(get_db)):
    machines = [machine_dict(db, item) for item in db.scalars(select(Machine)).all()]
    readings = db.scalars(select(SensorReading).order_by(SensorReading.timestamp.desc()).limit(500)).all()
    frame = pd.DataFrame([{
        "temperature": item.temperature, "vibration": item.vibration,
        "efficiency": item.efficiency, "power_kw": item.power_kw,
    } for item in readings])
    alerts = db.scalars(select(Alert).where(Alert.acknowledged.is_(False))).all()
    return {
        "total_machines": len(machines),
        "active_machines": sum(item["operational_status"] == "RUNNING" for item in machines),
        "healthy_machines": sum(item["health_score"] >= 75 for item in machines),
        "warning_machines": sum(45 <= item["health_score"] < 75 for item in machines),
        "critical_machines": sum(item["health_score"] < 45 for item in machines),
        "average_health": round(sum(item["health_score"] for item in machines) / max(1, len(machines)), 1),
        "production_efficiency": round(frame["efficiency"].mean(), 1) if not frame.empty else 0,
        "active_alerts": len(alerts),
        "temperature_average": round(frame["temperature"].mean(), 1) if not frame.empty else 0,
        "vibration_average": round(frame["vibration"].mean(), 2) if not frame.empty else 0,
    }


@app.get("/api/settings/status")
def settings_status():
    return {
        "backend": "connected",
        "database": "sqlite",
        "ai_inference": "nvidia_nim_configured" if nim_client.configured else "local_rules_fallback",
        "nim_configured": nim_client.configured,
        "nim_model": settings.nim_model,
        "nim_api_key_present": bool(settings.nim_api_key),
        "nemo_agent_toolkit": nemo_adapter.status(),
        "embedding_provider": "nvidia_nim_configured" if NIMClient(model=settings.embedding_model).configured else "local_fallback",
        "omniverse_connection": "not_configured",
    }


@app.websocket("/ws/factory")
async def factory_websocket(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        await websocket.send_json({"type": "connected", "timestamp": datetime.now(timezone.utc).isoformat()})
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)


static_dir = settings.data_dir.parent / "static"
if static_dir.is_dir():
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="frontend")
