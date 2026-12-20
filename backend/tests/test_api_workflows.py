from fastapi.testclient import TestClient

from app.main import app


def test_api_health_machines_and_human_approval_workflow():
    with TestClient(app) as client:
        assert client.get("/api/health").json()["status"] == "ok"
        machines = client.get("/api/machines").json()
        assert len(machines) == 5

        rejected_result = client.post("/api/simulation/inject-anomaly", json={
            "machine_id": "ROBOT-002", "anomaly_type": "high_vibration",
        })
        assert rejected_result.status_code == 200
        rejected_workflow = rejected_result.json()["workflow"]
        assert rejected_workflow["state"] == "AWAITING_APPROVAL"
        assert len(rejected_workflow["messages"]) >= 5
        assert client.get(f"/api/workflows/{rejected_workflow['id']}").status_code == 200
        rejected = client.post(f"/api/workflows/{rejected_workflow['id']}/reject", json={"comment": "Operator rejected"})
        assert rejected.status_code == 200
        assert rejected.json()["state"] == "REJECTED"
        assert rejected.json()["approvals"][0]["approved"] is False
        assert client.get("/api/machines/ROBOT-002").json()["operational_status"] == "RUNNING"

        approved_result = client.post("/api/simulation/inject-anomaly", json={
            "machine_id": "CNC-001", "anomaly_type": "high_temperature",
        })
        approved_workflow = approved_result.json()["workflow"]
        assert approved_workflow["state"] == "AWAITING_APPROVAL"
        assert approved_workflow["requires_human_approval"] is True
        assert client.get("/api/machines/CNC-001").json()["operational_status"] == "RUNNING"
        assert client.get("/api/alerts").json()
        approved = client.post(f"/api/workflows/{approved_workflow['id']}/approve", json={"comment": "Approved for simulation"})
        assert approved.status_code == 200
        assert approved.json()["state"] == "EXECUTED"
        assert client.get("/api/machines/CNC-001").json()["operational_status"] == "STOPPED"
        assert client.get("/api/digital-twin/state").json()["factory"] == "FactoryMind Smart Factory"
        assert client.get("/api/agents/logs").json()
        assert client.get("/api/analytics/overview").json()["total_machines"] == 5
        assert client.post(f"/api/workflows/{approved_workflow['id']}/approve", json={}).status_code == 409
