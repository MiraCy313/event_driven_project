from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Iterable

from .events import Event
from .topics import IMAGE_SUBMITTED


class EventGenerator:
    def __init__(self, seed: int = 530) -> None:
        self._random = random.Random(seed)

    def image_events(self, count: int) -> list[Event]:
        events: list[Event] = []
        for index in range(count):
            image_id = f"img_{index:04d}"
            camera = self._random.choice(["camera_A", "camera_B"])
            events.append(
                Event.create(
                    IMAGE_SUBMITTED,
                    {
                        "image_id": image_id,
                        "path": f"data/images/{image_id}.jpg",
                        "source": camera,
                    },
                    event_id=f"evt_submit_{image_id}",
                )
            )
        return events

    def replay(self, path: str | Path) -> Iterable[Event]:
        with Path(path).open("r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    yield Event.from_dict(json.loads(line))

