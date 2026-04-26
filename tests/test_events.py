import pytest
from annotation_system.events import Event
from annotation_system.generator import EventGenerator
from annotation_system.topics import IMAGE_SUBMITTED


def test_valid_event_has_required_fields():
    event = Event.create(IMAGE_SUBMITTED, {"image_id": "img_1"})
    raw = event.to_dict()
    assert {"topic", "event_id", "payload", "timestamp"} <= raw.keys()
    assert Event.from_dict(raw) == event


def test_malformed_event_is_rejected():
    raw = {"type": "publish", "topic": IMAGE_SUBMITTED, "event_id": "evt_1"}
    with pytest.raises(ValueError, match="missing fields"):
        Event.from_dict(raw)


def test_generator_is_deterministic_with_seed():
    first = [event.to_dict() for event in EventGenerator(seed=7).image_events(2)]
    second = [event.to_dict() for event in EventGenerator(seed=7).image_events(2)]
    assert first == second
