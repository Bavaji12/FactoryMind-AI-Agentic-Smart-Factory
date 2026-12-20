import hashlib
import re
from pathlib import Path

import numpy as np


class MaintenanceKnowledgeBase:
    """Local deterministic vector index for bundled maintenance notes."""

    def __init__(self, knowledge_dir: Path, dimensions: int = 128):
        self.dimensions = dimensions
        self.documents = []
        if knowledge_dir.exists():
            for path in sorted(knowledge_dir.glob("*.md")):
                text = path.read_text(encoding="utf-8")
                self.documents.append({
                    "source": path.name,
                    "text": text,
                    "vector": self._embed(text),
                })

    def _embed(self, text: str) -> np.ndarray:
        vector = np.zeros(self.dimensions, dtype=float)
        for token in re.findall(r"[a-z0-9]+", text.lower()):
            index = int.from_bytes(hashlib.sha256(token.encode()).digest()[:4], "big") % self.dimensions
            vector[index] += 1
        norm = np.linalg.norm(vector)
        return vector / norm if norm else vector

    def retrieve(self, query: str, limit: int = 3) -> list[dict]:
        query_vector = self._embed(query)
        ranked = []
        for doc in self.documents:
            similarity = float(np.dot(query_vector, doc["vector"]))
            if similarity > 0:
                ranked.append((similarity, doc))
        ranked.sort(key=lambda item: item[0], reverse=True)
        return [
            {
                "source": doc["source"],
                "excerpt": doc["text"][:500],
                "retrieval": "local_hash_vector",
                "similarity": round(score, 4),
            }
            for score, doc in ranked[:limit]
        ]
