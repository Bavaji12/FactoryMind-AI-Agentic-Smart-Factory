from app.ai.nim_client import NIMClient
from app.ai.nim_client import NVIDIAInferenceError


class NemotronService:
    """Optional Nemotron chat adapter; callers retain deterministic local behavior on opt-out."""

    def __init__(self, client: NIMClient | None = None):
        self.client = client or NIMClient()

    @property
    def configured(self) -> bool:
        return self.client.configured

    async def explain(self, prompt: str) -> str:
        result = await self.client.chat([{"role": "user", "content": prompt}])
        try:
            return result["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise NVIDIAInferenceError("NVIDIA NIM returned an unexpected chat response shape.") from exc
