from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
import json

from .events import Event


EventHandler = Callable[[Event], None]


class Broker:
    def publish(self, event: Event) -> None:
        raise NotImplementedError

    def subscribe(self, topic: str, handler: EventHandler) -> None:
        raise NotImplementedError


class InMemoryBroker(Broker):
    def __init__(self) -> None:
        self._subscribers: dict[str, list[EventHandler]] = defaultdict(list)
        self.dead_letters: list[Event] = []

    def publish(self, event: Event) -> None:
        Event.from_dict(event.to_dict())
        for handler in list(self._subscribers.get(event.topic, [])):
            try:
                handler(event)
            except Exception:
                self.dead_letters.append(event)

    def subscribe(self, topic: str, handler: EventHandler) -> None:
        self._subscribers[topic].append(handler)


class RedisBroker(Broker):
    def __init__(self, **redis_options: object) -> None:
        try:
            import redis
        except ImportError as error:
            raise RuntimeError("Install redis to use RedisBroker.") from error
        self._client = redis.Redis(**redis_options)
        self._subscribers: dict[str, list[EventHandler]] = defaultdict(list)
        self.dead_letters: list[Event] = []
        self._client.ping()

    def publish(self, event: Event) -> None:
        Event.from_dict(event.to_dict())
        message = json.dumps(event.to_dict())
        self._client.publish(event.topic, message)
        self._dispatch(event)

    def subscribe(self, topic: str, handler: EventHandler) -> None:
        self._subscribers[topic].append(handler)

    def listen_forever(self) -> None:
        pubsub = self._client.pubsub()
        for topic in self._subscribers:
            pubsub.subscribe(topic)
        for message in pubsub.listen():
            if message.get("type") != "message":
                continue
            event = Event.from_dict(json.loads(message["data"]))
            self._dispatch(event)

    def _dispatch(self, event: Event) -> None:
        for handler in list(self._subscribers.get(event.topic, [])):
            try:
                handler(event)
            except Exception:
                self.dead_letters.append(event)
