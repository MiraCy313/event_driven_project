from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


REQUIRED_EVENT_FIELDS = {"type", "topic", "event_id", "payload", "timestamp"}


@dataclass(frozen=True)
class Event:
    type: str
    topic: str
    event_id: str
    payload: dict[str, Any]
    timestamp: str

    @classmethod
    def create(cls, topic: str, payload: dict[str, Any], event_id: str | None = None) -> "Event":
        return cls(
            type="publish",
            topic=topic,
            event_id=event_id or f"evt_{uuid4().hex[:12]}",
            payload=payload,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "Event":
        missing = REQUIRED_EVENT_FIELDS - raw.keys()
        if missing:
            raise ValueError(f"event missing fields: {', '.join(sorted(missing))}")
        if raw["type"] != "publish":
            raise ValueError("event type must be publish")
        if not isinstance(raw["payload"], dict):
            raise ValueError("event payload must be an object")
        datetime.fromisoformat(str(raw["timestamp"]).replace("Z", "+00:00"))
        return cls(
            type=raw["type"],
            topic=raw["topic"],
            event_id=raw["event_id"],
            payload=raw["payload"],
            timestamp=raw["timestamp"],
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": self.type,
            "topic": self.topic,
            "event_id": self.event_id,
            "payload": self.payload,
            "timestamp": self.timestamp,
        }

