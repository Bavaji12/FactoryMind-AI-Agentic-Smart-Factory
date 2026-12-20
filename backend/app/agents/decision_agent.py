class DecisionMakingAgent:
    name = "DecisionMakingAgent"

    def decide(self, monitoring: dict, prediction: dict) -> dict:
        severity = monitoring["severity"]
        risk = prediction["risk_level"]
        priority = "CRITICAL" if severity == "CRITICAL" or risk == "CRITICAL" else (
            "HIGH" if severity == "HIGH" or risk == "HIGH" else (
                "MEDIUM" if severity == "MEDIUM" or risk == "MEDIUM" else "LOW"
            )
        )
        action, approval = {
            "LOW": ("CONTINUE_MONITORING", False),
            "MEDIUM": ("SCHEDULE_MAINTENANCE_INSPECTION", False),
            "HIGH": ("RECOMMEND_CONTROLLED_SLOWDOWN_AND_INSPECTION", False),
            "CRITICAL": ("REQUEST_EMERGENCY_SHUTDOWN", True),
        }[priority]
        # The decision is only a recommendation; critical execution is gated in the workflow service.
        return {
            "agent": self.name,
            "machine_id": monitoring["machine_id"],
            "decision": action,
            "priority": priority,
            "requires_human_approval": approval,
            "explanation": (
                f"{priority.title()} condition: {', '.join(monitoring['anomalies']) or prediction['reasoning']}"
            ),
        }
