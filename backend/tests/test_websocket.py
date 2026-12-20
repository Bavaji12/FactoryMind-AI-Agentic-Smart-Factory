from fastapi.testclient import TestClient

from app.main import app


def test_factory_websocket_delivers_simulation_status():
    with TestClient(app) as client:
        with client.websocket_connect("/ws/factory") as websocket:
            assert websocket.receive_json()["type"] == "connected"
            response = client.post("/api/simulation/start")
            assert response.status_code == 200
            start_events = []
            for _ in range(8):
                event = websocket.receive_json()
                start_events.append(event)
                if event == {"type": "simulation_status", "running": True}:
                    break
            assert any(event == {"type": "simulation_status", "running": True} for event in start_events)
            stopped = client.post("/api/simulation/stop")
            assert stopped.status_code == 200
            stop_events = []
            for _ in range(8):
                event = websocket.receive_json()
                stop_events.append(event)
                if event == {"type": "simulation_status", "running": False}:
                    break
            assert {"type": "simulation_status", "running": False} in stop_events
