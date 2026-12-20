from collections.abc import Sequence


class PredictiveIntelligenceAgent:
    name = "PredictiveIntelligenceAgent"

    def analyze(self, machine_id: str, report: dict, history: Sequence[dict]) -> dict:
        reading = report["sensor_reading"]
        # A transparent rules-based index, not a calibrated failure probability.
        score = 0
        evidence = []
        if reading["temperature"] >= 85:
            score += min(35, int((reading["temperature"] - 80) * 1.4))
            evidence.append("temperature exceeds the 85°C operating threshold")
        if reading["vibration"] >= 7:
            score += min(40, int((reading["vibration"] - 5) * 8))
            evidence.append("vibration exceeds the 7 mm/s alert threshold")
        if reading["pressure"] < 4 or reading["pressure"] > 8.5:
            score += 15
            evidence.append("pressure is outside the 4–8.5 bar operating range")
        if history:
            prior_vibration = [item["vibration"] for item in history[-10:]]
            mean_vibration = sum(prior_vibration) / len(prior_vibration)
            if reading["vibration"] > mean_vibration * 1.25:
                score += 10
                evidence.append(f"vibration is elevated versus recent mean ({mean_vibration:.1f} mm/s)")
        score = min(100, score)
        level = "CRITICAL" if score >= 75 else "HIGH" if score >= 50 else "MEDIUM" if score >= 25 else "LOW"
        issue = "Possible bearing degradation" if reading["vibration"] >= 7 else (
            "Cooling system stress" if reading["temperature"] >= 85 else "No immediate failure pattern detected"
        )
        return {
            "agent": self.name,
            "machine_id": machine_id,
            "predicted_failure": issue,
            "risk_score": score,
            "risk_level": level,
            "recommended_maintenance": "Inspect bearing and cooling system" if score >= 50 else (
                "Schedule a maintenance inspection" if score >= 25 else "Continue routine monitoring"
            ),
            "reasoning": "; ".join(evidence) if evidence else "Current reading remains within configured operating thresholds.",
            "evidence": evidence,
            "model_type": "explainable_rules_and_recent_history",
            "is_failure_probability": False,
        }
