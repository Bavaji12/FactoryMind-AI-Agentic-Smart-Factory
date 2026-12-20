import hashlib
import math
import re

from app.ai.nim_client import NIMClient
from app.config import settings


class EmbeddingService:
    def __init__(self, nim_client: NIMClient | None = None, dimensions: int = 128):
        self.nim_client = nim_client or NIMClient(model=settings.embedding_model)
        self.dimensions = dimensions

    @staticmethod
    def _local_vector(text: str, dimensions: int) -> list[float]:
        vector = [0.0] * dimensions
        for token in re.findall(r"[a-z0-9]+", text.lower()):
            index = int.from_bytes(hashlib.sha256(token.encode()).digest()[:4], "big") % dimensions
            vector[index] += 1
        norm = math.sqrt(sum(value * value for value in vector)) or 1
        return [value / norm for value in vector]

    async def embed(self, text: str) -> dict:
        if self.nim_client.configured:
            response = await self.nim_client.embed(text)
            try:
                vector = response["data"][0]["embedding"]
            except (KeyError, IndexError, TypeError) as exc:
                raise ValueError("NVIDIA NIM returned an unexpected embedding response shape.") from exc
            return {"model": settings.embedding_model, "vector": vector, "provider": "nvidia_nim"}
        return {
            "model": "local-hash-tfidf",
            "vector": self._local_vector(text, self.dimensions),
            "provider": "local_fallback",
        }
