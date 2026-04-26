import json
from unittest.mock import Mock, patch

from annotation_system.broker import RedisBroker
from annotation_system.events import Event
from annotation_system.topics import IMAGE_SUBMITTED


def test_redis_broker_publishes_event_to_topic():
    fake_client = Mock()
    fake_redis = Mock(return_value=fake_client)
    with patch.dict("sys.modules", {"redis": Mock(Redis=fake_redis)}):
        broker = RedisBroker(host="localhost", port=6379, decode_responses=True)

    event = Event.create(IMAGE_SUBMITTED, {"image_id": "img_1"}, event_id="evt_1")
    broker.publish(event)

    fake_client.publish.assert_called_once()
    topic, message = fake_client.publish.call_args.args
    assert topic == IMAGE_SUBMITTED
    assert json.loads(message)["event_id"] == "evt_1"
