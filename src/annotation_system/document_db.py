from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class DocumentDB:
    def __init__(self, path: str | Path = "data/db/documents.json") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._data = self._load()

    def upsert_annotation(self, image_id: str, record: dict[str, Any], event_id: str) -> bool:
        processed = self._data.setdefault("_processed_events", [])
        if event_id in processed:
            return False
        images = self._data.setdefault("images", {})
        current = images.get(image_id, {"image_id": image_id, "history": []})
        current.update(record)
        current.setdefault("history", []).append("inference.completed")
        images[image_id] = current
        processed.append(event_id)
        self._save()
        return True

    def get_image(self, image_id: str) -> dict[str, Any] | None:
        return self._data.get("images", {}).get(image_id)

    def all_images(self) -> list[dict[str, Any]]:
        return list(self._data.get("images", {}).values())

    def _load(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"images": {}, "_processed_events": []}
        with self.path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _save(self) -> None:
        with self.path.open("w", encoding="utf-8") as file:
            json.dump(self._data, file, indent=2, sort_keys=True)

