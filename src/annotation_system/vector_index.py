from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Protocol


class SearchIndex(Protocol):
    def add(self, object_id: str, image_id: str, label: str, vector: list[float]) -> None:
        ...

    def search(self, query_vector: list[float], top_k: int = 3) -> list[dict[str, object]]:
        ...


class VectorIndex:
    def __init__(self, path: str | Path = "data/db/vectors.json") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._vectors = self._load()

    def add(self, object_id: str, image_id: str, label: str, vector: list[float]) -> None:
        self._vectors[object_id] = {
            "object_id": object_id,
            "image_id": image_id,
            "label": label,
            "vector": vector,
        }
        self._save()

    def search(self, query_vector: list[float], top_k: int = 3) -> list[dict[str, object]]:
        scored = []
        for item in self._vectors.values():
            score = _cosine(query_vector, item["vector"])
            scored.append({**item, "score": score})
        return sorted(scored, key=lambda item: item["score"], reverse=True)[:top_k]

    def _load(self) -> dict[str, dict[str, object]]:
        if not self.path.exists():
            return {}
        with self.path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _save(self) -> None:
        with self.path.open("w", encoding="utf-8") as file:
            json.dump(self._vectors, file, indent=2, sort_keys=True)


def _cosine(left: list[float], right: list[float]) -> float:
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


class FaissVectorIndex:
    def __init__(
        self,
        index_path: str | Path = "data/db/faiss.index",
        metadata_path: str | Path = "data/db/faiss_metadata.json",
        dimension: int = 4,
    ) -> None:
        try:
            import faiss
            import numpy as np
        except ImportError as error:
            raise RuntimeError("Install faiss-cpu and numpy to use FaissVectorIndex.") from error
        self.faiss = faiss
        self.np = np
        self.index_path = Path(index_path)
        self.metadata_path = Path(metadata_path)
        self.dimension = dimension
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        self.metadata_path.parent.mkdir(parents=True, exist_ok=True)
        self.metadata = self._load_metadata()
        self.index = self._load_index()

    def add(self, object_id: str, image_id: str, label: str, vector: list[float]) -> None:
        if object_id in self.metadata:
            return
        row = self._normalize(vector)
        self.index.add(row)
        self.metadata[object_id] = {
            "row": self.index.ntotal - 1,
            "object_id": object_id,
            "image_id": image_id,
            "label": label,
            "vector": vector,
        }
        self._save()

    def search(self, query_vector: list[float], top_k: int = 3) -> list[dict[str, object]]:
        if self.index.ntotal == 0:
            return []
        scores, rows = self.index.search(self._normalize(query_vector), min(top_k, self.index.ntotal))
        by_row = {item["row"]: item for item in self.metadata.values()}
        results = []
        for score, row in zip(scores[0], rows[0]):
            if int(row) == -1:
                continue
            item = by_row[int(row)]
            results.append(
                {
                    "object_id": item["object_id"],
                    "image_id": item["image_id"],
                    "label": item["label"],
                    "vector": item["vector"],
                    "score": float(score),
                }
            )
        return results

    def _load_index(self):
        if self.index_path.exists():
            return self.faiss.read_index(str(self.index_path))
        return self.faiss.IndexFlatIP(self.dimension)

    def _load_metadata(self) -> dict[str, dict[str, object]]:
        if not self.metadata_path.exists():
            return {}
        with self.metadata_path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _normalize(self, vector: list[float]):
        array = self.np.array([vector], dtype="float32")
        self.faiss.normalize_L2(array)
        return array

    def _save(self) -> None:
        self.faiss.write_index(self.index, str(self.index_path))
        with self.metadata_path.open("w", encoding="utf-8") as file:
            json.dump(self.metadata, file, indent=2, sort_keys=True)
