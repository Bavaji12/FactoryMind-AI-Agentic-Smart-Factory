from app.simulation.factory_simulator import MACHINES


def build_twin_state(machine_payloads: list[dict]) -> dict:
    return {
        "factory": "FactoryMind Smart Factory",
        "provider": "backend_state_api",
        "machines": [
            {
                "id": item["id"],
                "type": MACHINES.get(item["id"], (item.get("machine_type", "Machine"),))[0],
                "machine_type": item.get("machine_type", "Machine"),
                "health": "CRITICAL" if item["health_score"] < 45 else "WARNING" if item["health_score"] < 75 else "HEALTHY",
                "health_score": item["health_score"],
                "latest_reading": item.get("latest_reading"),
                "temperature": item.get("latest_reading", {}).get("temperature"),
                "vibration": item.get("latest_reading", {}).get("vibration"),
                "visual_status": "RED" if item["health_score"] < 45 else "AMBER" if item["health_score"] < 75 else "GREEN",
                "operational_status": item["operational_status"],
            }
            for item in machine_payloads
        ],
    }
