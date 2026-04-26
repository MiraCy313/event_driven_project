from __future__ import annotations

import hashlib
from typing import Any

from .broker import Broker
from .document_db import DocumentDB
from .events import Event
from .topics import (
    ANNOTATION_STORED,
    EMBEDDING_CREATED,
    IMAGE_SUBMITTED,
    INFERENCE_COMPLETED,
    QUERY_COMPLETED,
    QUERY_SUBMITTED,
)
from .vector_index import SearchIndex


LABEL_VECTORS = {
    "car": [1.0, 0.0, 0.0, 0.0],
    "person": [0.0, 1.0, 0.0, 0.0],
    "tree": [0.0, 0.0, 1.0, 0.0],
    "building": [0.0, 0.0, 0.0, 1.0],
}


class UploadService:
    def __init__(self, broker: Broker) -> None:
        self.broker = broker

    def submit(self, image_id: str, path: str, source: str = "cli") -> None:
        self.broker.publish(
            Event.create(
                IMAGE_SUBMITTED,
                {"image_id": image_id, "path": path, "source": source},
                event_id=f"evt_submit_{image_id}",
            )
        )


class InferenceService:
    def __init__(self, broker: Broker) -> None:
        self.broker = broker
        self.seen_events: set[str] = set()
        broker.subscribe(IMAGE_SUBMITTED, self.handle_image_submitted)

    def handle_image_submitted(self, event: Event) -> None:
        if event.event_id in self.seen_events:
            return
        self.seen_events.add(event.event_id)
        payload = event.payload
        image_id = str(payload["image_id"])
        objects = _simulate_objects(image_id, str(payload.get("path", "")))
        self.broker.publish(
            Event.create(
                INFERENCE_COMPLETED,
                {
                    "image_id": image_id,
                    "path": payload.get("path"),
                    "source": payload.get("source"),
                    "model_version": "sim-1",
                    "objects": objects,
                },
                event_id=f"evt_inference_{image_id}",
            )
        )


class AnnotationService:
    def __init__(self, broker: Broker, document_db: DocumentDB) -> None:
        self.broker = broker
        self.document_db = document_db
        broker.subscribe(INFERENCE_COMPLETED, self.handle_inference_completed)

    def handle_inference_completed(self, event: Event) -> None:
        image_id = str(event.payload["image_id"])
        stored = self.document_db.upsert_annotation(
            image_id,
            {
                "path": event.payload.get("path"),
                "source": event.payload.get("source"),
                "model_version": event.payload.get("model_version"),
                "objects": event.payload.get("objects", []),
                "review": {"status": "unreviewed", "notes": []},
            },
            event.event_id,
        )
        if stored:
            self.broker.publish(
                Event.create(
                    ANNOTATION_STORED,
                    {"image_id": image_id},
                    event_id=f"evt_annotation_{image_id}",
                )
            )


class EmbeddingService:
    def __init__(self, broker: Broker) -> None:
        self.broker = broker
        self.seen_events: set[str] = set()
        broker.subscribe(INFERENCE_COMPLETED, self.handle_inference_completed)

    def handle_inference_completed(self, event: Event) -> None:
        if event.event_id in self.seen_events:
            return
        self.seen_events.add(event.event_id)
        image_id = str(event.payload["image_id"])
        embeddings = []
        for item in event.payload.get("objects", []):
            label = str(item["label"])
            object_id = f"{image_id}:{item['object_index']}"
            embeddings.append(
                {
                    "object_id": object_id,
                    "image_id": image_id,
                    "label": label,
                    "vector": LABEL_VECTORS.get(label, [0.25, 0.25, 0.25, 0.25]),
                }
            )
        self.broker.publish(
            Event.create(
                EMBEDDING_CREATED,
                {"image_id": image_id, "embeddings": embeddings},
                event_id=f"evt_embedding_{image_id}",
            )
        )


class VectorIndexService:
    def __init__(self, broker: Broker, index: SearchIndex) -> None:
        self.index = index
        self.seen_events: set[str] = set()
        broker.subscribe(EMBEDDING_CREATED, self.handle_embedding_created)

    def handle_embedding_created(self, event: Event) -> None:
        if event.event_id in self.seen_events:
            return
        self.seen_events.add(event.event_id)
        for item in event.payload.get("embeddings", []):
            self.index.add(
                str(item["object_id"]),
                str(item["image_id"]),
                str(item["label"]),
                item["vector"],
            )


class QueryService:
    def __init__(self, broker: Broker, index: SearchIndex) -> None:
        self.broker = broker
        self.index = index
        self.last_result: dict[str, Any] | None = None
        broker.subscribe(QUERY_SUBMITTED, self.handle_query_submitted)
        broker.subscribe(QUERY_COMPLETED, self.handle_query_completed)

    def search(self, text: str, top_k: int = 3) -> dict[str, Any] | None:
        self.last_result = None
        self.broker.publish(Event.create(QUERY_SUBMITTED, {"text": text, "top_k": top_k}))
        return self.last_result

    def handle_query_submitted(self, event: Event) -> None:
        text = str(event.payload.get("text", ""))
        query_vector = text_to_vector(text)
        results = self.index.search(query_vector, int(event.payload.get("top_k", 3)))
        self.broker.publish(Event.create(QUERY_COMPLETED, {"query": text, "results": results}))

    def handle_query_completed(self, event: Event) -> None:
        self.last_result = event.payload


def register_pipeline(
    broker: Broker,
    document_db: DocumentDB,
    vector_index: SearchIndex,
) -> QueryService:
    InferenceService(broker)
    AnnotationService(broker, document_db)
    EmbeddingService(broker)
    VectorIndexService(broker, vector_index)
    return QueryService(broker, vector_index)


def text_to_vector(text: str) -> list[float]:
    lowered = text.lower()
    for label, vector in LABEL_VECTORS.items():
        if label in lowered:
            return vector
    return [0.25, 0.25, 0.25, 0.25]


def _simulate_objects(image_id: str, path: str) -> list[dict[str, Any]]:
    labels = list(LABEL_VECTORS)
    digest = hashlib.sha256(f"{image_id}:{path}".encode("utf-8")).digest()
    count = 1 + digest[0] % 2
    objects = []
    for index in range(count):
        label = labels[digest[index + 1] % len(labels)]
        objects.append(
            {
                "object_index": index,
                "label": label,
                "bbox": [10 + index * 20, 20, 80 + index * 20, 120],
                "conf": round(0.80 + (digest[index + 4] % 15) / 100, 2),
            }
        )
    return objects
