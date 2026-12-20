import httpx

from app.config import settings


class NVIDIAInferenceError(RuntimeError):
    pass


class NIMClient:
    def __init__(self, base_url: str = settings.nim_base_url, api_key: str = settings.nim_api_key, model: str = settings.nim_model):
        self.base_url, self.api_key, self.model = base_url.rstrip("/"), api_key, model

    @property
    def configured(self) -> bool:
        return bool(self.base_url and self.api_key)

    def endpoint(self, path: str) -> str:
        versioned_base = self.base_url if self.base_url.endswith("/v1") else f"{self.base_url}/v1"
        return f"{versioned_base}/{path.lstrip('/')}"

    async def chat(self, messages: list[dict], timeout_seconds: float = 20) -> dict:
        if not self.configured:
            raise NVIDIAInferenceError("NVIDIA NIM is not configured; no external inference request was made.")
        try:
            async with httpx.AsyncClient(timeout=timeout_seconds) as client:
                response = await client.post(
                    self.endpoint("chat/completions"),
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={"model": self.model, "messages": messages, "temperature": 0.2},
                )
                response.raise_for_status()
                return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise NVIDIAInferenceError(f"NVIDIA NIM request failed: {exc}") from exc

    async def embed(self, text: str, timeout_seconds: float = 20) -> dict:
        if not self.configured:
            raise NVIDIAInferenceError("NVIDIA NIM is not configured; no external embedding request was made.")
        try:
            async with httpx.AsyncClient(timeout=timeout_seconds) as client:
                response = await client.post(
                    self.endpoint("embeddings"),
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={"model": self.model, "input": text},
                )
                response.raise_for_status()
                return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise NVIDIAInferenceError(f"NVIDIA NIM embedding request failed: {exc}") from exc
