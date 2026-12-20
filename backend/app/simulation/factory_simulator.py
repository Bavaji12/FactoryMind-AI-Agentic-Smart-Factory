import random


MACHINES = {
    "CNC-001": ("CNC Milling Center", 60, 2.0, 6.0, 1800, 18.0, 94.0),
    "ROBOT-002": ("Articulated Robotic Arm", 55, 1.5, 5.5, 1450, 12.0, 96.0),
    "CONVEYOR-003": ("Smart Conveyor", 48, 1.0, 4.8, 900, 8.0, 97.0),
    "PRESS-004": ("Hydraulic Press", 66, 2.8, 7.2, 1200, 24.0, 92.0),
    "ASSEMBLY-005": ("Assembly Workcell", 52, 1.8, 5.8, 1100, 14.0, 95.0),
}


class FactorySimulator:
    def __init__(self, seed: int | None = None):
        self.random = random.Random(seed)
        self.injected: dict[str, str] = {}

    def reading(self, machine_id: str) -> dict:
        if machine_id not in MACHINES:
            raise KeyError(machine_id)
        _, temp, vibration, pressure, rpm, power, efficiency = MACHINES[machine_id]
        result = {
            "temperature": round(self.random.gauss(temp, 2.0), 1),
            "vibration": round(max(0.1, self.random.gauss(vibration, 0.35)), 2),
            "pressure": round(self.random.gauss(pressure, 0.2), 2),
            "rpm": max(0, int(self.random.gauss(rpm, rpm * 0.025))),
            "power_kw": round(max(0, self.random.gauss(power, power * 0.035)), 2),
            "efficiency": round(min(100, max(0, self.random.gauss(efficiency, 1.1))), 1),
        }
        anomaly = self.injected.get(machine_id)
        if anomaly == "high_temperature":
            result["temperature"] = 105.0
        elif anomaly == "high_vibration":
            result["vibration"] = 11.5
        elif anomaly == "pressure_anomaly":
            result["pressure"] = 2.2
        return result

    def inject(self, machine_id: str, anomaly_type: str) -> None:
        if machine_id not in MACHINES:
            raise KeyError(machine_id)
        self.injected[machine_id] = anomaly_type

    def reset(self, machine_id: str) -> None:
        self.injected.pop(machine_id, None)
