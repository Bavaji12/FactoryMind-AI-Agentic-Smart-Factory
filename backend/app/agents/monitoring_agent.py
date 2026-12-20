from datetime import datetime, timezone


class MonitoringAgent:
    name = "MonitoringAgent"

    def analyze(self, machine_id: str, reading: dict) -> dict:
        anomalies = []
        if reading["temperature"] >= 85:
            anomalies.append("High operating temperature")
        if reading["vibration"] >= 7:
            anomalies.append("Abnormal vibration")
        if not 4.0 <= reading["pressure"] <= 8.5:
            anomalies.append("Pressure outside operating range")
        if reading["rpm"] <= 0:
            anomalies.append("Unexpected motor stoppage")
        severity = "CRITICAL" if reading["temperature"] >= 100 or reading["vibration"] >= 10 else (
            "HIGH" if len(anomalies) >= 2 else "MEDIUM"
        )
        if not anomalies:
            severity = "LOW"
        return {
            "agent": self.name,
            "machine_id": machine_id,
            "status": "ANOMALY_DETECTED" if anomalies else "NORMAL",
            "anomalies": anomalies,
            "severity": severity,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "sensor_reading": reading,
        }
