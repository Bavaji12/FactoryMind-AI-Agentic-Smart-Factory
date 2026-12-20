from time import perf_counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.decision_agent import DecisionMakingAgent
from app.agents.execution_agent import ExecutionOrchestrationAgent
from app.agents.monitoring_agent import MonitoringAgent
from app.agents.predictive_agent import PredictiveIntelligenceAgent
from app.models import (
    AgentExecution, AgentMessage, Alert, Anomaly, Decision, Machine,
    MaintenanceRecord, Prediction, SensorReading, Workflow,
)
from app.services.knowledge_base import MaintenanceKnowledgeBase


class FactoryOrchestrator:
    def __init__(self, knowledge_base: MaintenanceKnowledgeBase):
        self.monitoring = MonitoringAgent()
        self.predictive = PredictiveIntelligenceAgent()
        self.decision = DecisionMakingAgent()
        self.execution = ExecutionOrchestrationAgent()
        self.knowledge_base = knowledge_base

    def analyze(self, db: Session, machine_id: str) -> dict:
        machine = db.get(Machine, machine_id)
        if not machine:
            raise KeyError(machine_id)
        reading_model = db.scalar(
            select(SensorReading).where(SensorReading.machine_id == machine_id).order_by(SensorReading.timestamp.desc()).limit(1)
        )
        if not reading_model:
            raise ValueError(f"No sensor readings are available for {machine_id}.")
        reading = {
            "temperature": reading_model.temperature,
            "vibration": reading_model.vibration,
            "pressure": reading_model.pressure,
            "rpm": reading_model.rpm,
            "power_kw": reading_model.power_kw,
            "efficiency": reading_model.efficiency,
        }
        history_models = db.scalars(
            select(SensorReading).where(SensorReading.machine_id == machine_id)
            .order_by(SensorReading.timestamp.desc()).limit(50)
        ).all()
        history_models.reverse()
        history = [{"temperature": item.temperature, "vibration": item.vibration, "pressure": item.pressure} for item in history_models]

        workflow = Workflow(machine_id=machine_id, state="MONITORING", priority="LOW", decision="ANALYSIS_IN_PROGRESS", explanation="")
        db.add(workflow)
        db.flush()
        reports = {}
        agent_steps = [
            ("MonitoringAgent", lambda: self.monitoring.analyze(machine_id, reading)),
            ("PredictiveIntelligenceAgent", lambda: self.predictive.analyze(machine_id, reports["monitoring"], history)),
            ("DecisionMakingAgent", lambda: self.decision.decide(reports["monitoring"], reports["prediction"])),
            ("ExecutionOrchestrationAgent", lambda: self.execution.prepare(reports["decision"])),
        ]
        workflow_states = ["MONITORING", "PREDICTING", "DECISION_PENDING", "AWAITING_APPROVAL"]
        for index, (agent_name, execute) in enumerate(agent_steps):
            workflow.state = workflow_states[index]
            started = perf_counter()
            result = execute()
            duration = int((perf_counter() - started) * 1000)
            key = ("monitoring", "prediction", "decision", "execution")[index]
            reports[key] = result
            db.add(AgentExecution(workflow_id=workflow.id, agent=agent_name, status="COMPLETED", duration_ms=duration, output=result))

        query = reports["prediction"]["predicted_failure"] + " " + reports["prediction"]["reasoning"]
        reports["knowledge_references"] = self.knowledge_base.retrieve(query)
        workflow.reports = reports
        workflow.priority = reports["decision"]["priority"]
        workflow.decision = reports["decision"]["decision"]
        workflow.explanation = reports["decision"]["explanation"]
        workflow.requires_human_approval = reports["decision"]["requires_human_approval"]
        workflow.state = "AWAITING_APPROVAL" if workflow.requires_human_approval else "COMPLETED"
        machine.health_score = max(0, 100 - reports["prediction"]["risk_score"])
        db.add(Anomaly(
            workflow_id=workflow.id, machine_id=machine_id,
            severity=reports["monitoring"]["severity"], details=reports["monitoring"],
        ))
        db.add(Prediction(
            workflow_id=workflow.id, machine_id=machine_id,
            predicted_failure=reports["prediction"]["predicted_failure"],
            risk_score=reports["prediction"]["risk_score"],
            risk_level=reports["prediction"]["risk_level"],
            recommendation=reports["prediction"]["recommended_maintenance"],
            reasoning=reports["prediction"]["reasoning"],
        ))
        db.add(Decision(
            workflow_id=workflow.id, machine_id=machine_id,
            action=workflow.decision, priority=workflow.priority,
            requires_human_approval=workflow.requires_human_approval,
            explanation=workflow.explanation,
        ))
        if reports["monitoring"]["anomalies"]:
            db.add(Alert(
                workflow_id=workflow.id,
                machine_id=machine_id,
                severity=reports["decision"]["priority"],
                title=", ".join(reports["monitoring"]["anomalies"]),
                explanation=reports["decision"]["explanation"],
            ))
        self._message(db, workflow, "SensorSimulator", "MonitoringAgent", "SENSOR_READING", reading)
        self._message(db, workflow, "MonitoringAgent", "PredictiveIntelligenceAgent", "ANOMALY_REPORT", reports["monitoring"])
        self._message(db, workflow, "PredictiveIntelligenceAgent", "DecisionMakingAgent", "PREDICTION_REPORT", reports["prediction"])
        self._message(db, workflow, "DecisionMakingAgent", "ExecutionOrchestrationAgent", "DECISION_REPORT", reports["decision"])
        self._message(db, workflow, "ExecutionOrchestrationAgent", "Dashboard", "WORKFLOW_UPDATE", reports["execution"])
        if workflow.requires_human_approval:
            self._message(db, workflow, "ExecutionOrchestrationAgent", "HumanApproval", "APPROVAL_REQUEST", reports["decision"])
        else:
            db.add(MaintenanceRecord(
                machine_id=machine_id, workflow_id=workflow.id,
                action=workflow.decision, status="RECOMMENDATION_RECORDED",
            ))
        db.commit()
        db.refresh(workflow)
        return workflow_to_dict(workflow)

    @staticmethod
    def _message(db: Session, workflow: Workflow, source: str, target: str, event_type: str, payload: dict) -> None:
        db.add(AgentMessage(
            workflow_id=workflow.id, source_agent=source, target_agent=target,
            machine_id=workflow.machine_id, event_type=event_type,
            priority=workflow.priority, payload=payload, correlation_id=workflow.id,
        ))


def workflow_to_dict(workflow: Workflow) -> dict:
    return {
        "id": workflow.id,
        "machine_id": workflow.machine_id,
        "state": workflow.state,
        "priority": workflow.priority,
        "decision": workflow.decision,
        "explanation": workflow.explanation,
        "requires_human_approval": workflow.requires_human_approval,
        "created_at": workflow.created_at.isoformat(),
        "reports": workflow.reports or {},
        "messages": [
            {
                "message_id": message.id,
                "source_agent": message.source_agent,
                "target_agent": message.target_agent,
                "machine_id": message.machine_id,
                "event_type": message.event_type,
                "payload": message.payload,
                "priority": message.priority,
                "timestamp": message.timestamp.isoformat(),
                "correlation_id": message.correlation_id,
            }
            for message in sorted(workflow.messages, key=lambda item: item.timestamp)
        ],
        "approvals": [
            {"id": item.id, "approved": item.approved, "actor": item.actor, "comment": item.comment, "created_at": item.created_at.isoformat()}
            for item in workflow.approvals
        ],
    }
