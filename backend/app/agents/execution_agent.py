class ExecutionOrchestrationAgent:
    name = "ExecutionOrchestrationAgent"

    def prepare(self, decision: dict) -> dict:
        return {
            "agent": self.name,
            "machine_id": decision["machine_id"],
            "workflow_state": "AWAITING_APPROVAL" if decision["requires_human_approval"] else "DECISION_PENDING",
            "action": decision["decision"],
            "requires_human_approval": decision["requires_human_approval"],
            "executed": False,
        }
