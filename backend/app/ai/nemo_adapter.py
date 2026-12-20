class NeMoAgentToolkitAdapter:
    """Explicit extension seam. This prototype does not claim the NeMo toolkit is active."""

    def __init__(self):
        self.available = False

    def status(self) -> dict:
        return {
            "available": self.available,
            "provider": "adapter_not_configured",
            "integration_path": "Install NVIDIA NeMo Agent Toolkit, then implement this adapter against its supported workflow, evaluation, and observability APIs.",
        }
