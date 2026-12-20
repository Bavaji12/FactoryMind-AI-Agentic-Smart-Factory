from app.agents.decision_agent import DecisionMakingAgent
from app.agents.monitoring_agent import MonitoringAgent
from app.agents.predictive_agent import PredictiveIntelligenceAgent
from app.simulation.factory_simulator import FactorySimulator, MACHINES


def test_sensor_simulator_returns_valid_machine_sensor_values():
    simulator = FactorySimulator(seed=42)
    reading = simulator.reading("CNC-001")
    assert set(reading) == {"temperature", "vibration", "pressure", "rpm", "power_kw", "efficiency"}
    assert 0 < reading["temperature"] < 100
    assert 0 <= reading["efficiency"] <= 100
    assert set(MACHINES) == {"CNC-001", "ROBOT-002", "CONVEYOR-003", "PRESS-004", "ASSEMBLY-005"}


def test_monitoring_detects_temperature_and_vibration_anomalies():
    report = MonitoringAgent().analyze("CNC-001", {
        "temperature": 95, "vibration": 8.7, "pressure": 6.2,
        "rpm": 1200, "power_kw": 18, "efficiency": 80,
    })
    assert report["status"] == "ANOMALY_DETECTED"
    assert "High operating temperature" in report["anomalies"]
    assert "Abnormal vibration" in report["anomalies"]
    assert report["severity"] == "HIGH"


def test_predictive_risk_is_explainable_and_not_a_failure_probability():
    reading = {"temperature": 95, "vibration": 8.7, "pressure": 6.2, "rpm": 1200, "power_kw": 18, "efficiency": 80}
    report = MonitoringAgent().analyze("CNC-001", reading)
    prediction = PredictiveIntelligenceAgent().analyze("CNC-001", report, [{"vibration": 2.0}])
    assert 0 <= prediction["risk_score"] <= 100
    assert prediction["risk_level"] in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
    assert prediction["evidence"]
    assert prediction["is_failure_probability"] is False


def test_decision_rules_gate_only_critical_actions():
    decision_agent = DecisionMakingAgent()
    cases = [
        ("LOW", "CONTINUE_MONITORING", False),
        ("MEDIUM", "SCHEDULE_MAINTENANCE_INSPECTION", False),
        ("HIGH", "RECOMMEND_CONTROLLED_SLOWDOWN_AND_INSPECTION", False),
        ("CRITICAL", "REQUEST_EMERGENCY_SHUTDOWN", True),
    ]
    for priority, action, approval in cases:
        report = decision_agent.decide(
            {"machine_id": "CNC-001", "severity": priority, "anomalies": ["test"]},
            {"risk_level": "LOW", "reasoning": "test"},
        )
        assert report["priority"] == priority
        assert report["decision"] == action
        assert report["requires_human_approval"] is approval


def test_injected_anomaly_is_repeatable_until_reset():
    simulator = FactorySimulator(seed=1)
    simulator.inject("CNC-001", "high_temperature")
    assert simulator.reading("CNC-001")["temperature"] == 105.0
    simulator.reset("CNC-001")
    assert simulator.reading("CNC-001")["temperature"] != 105.0
