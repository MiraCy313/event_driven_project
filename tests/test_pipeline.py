from pathlib import Path

from annotation_system.broker import InMemoryBroker
from annotation_system.document_db import DocumentDB
from annotation_system.events import Event
from annotation_system.services import UploadService, register_pipeline
from annotation_system.topics import IMAGE_SUBMITTED
from annotation_system.vector_index import VectorIndex


def test_duplicate_events_do_not_duplicate_document_state():
    root = _test_dir("duplicate")
    broker = InMemoryBroker()
    document_db = DocumentDB(root / "docs.json")
    vector_index = VectorIndex(root / "vectors.json")
    register_pipeline(broker, document_db, vector_index)
    event = Event.create(
        IMAGE_SUBMITTED,
        {"image_id": "img_1", "path": "data/images/img_1.jpg", "source": "test"},
        event_id="evt_submit_img_1",
    )

    broker.publish(event)
    broker.publish(event)

    images = document_db.all_images()
    assert len(images) == 1
    assert len(images[0]["history"]) == 1


def test_upload_indexes_objects_and_search_returns_results():
    root = _test_dir("search")
    broker = InMemoryBroker()
    document_db = DocumentDB(root / "docs.json")
    vector_index = VectorIndex(root / "vectors.json")
    query_service = register_pipeline(broker, document_db, vector_index)
    UploadService(broker).submit("img_2", "data/images/img_2.jpg", "test")

    result = query_service.search("car", top_k=2)

    assert result is not None
    assert "results" in result
    assert len(result["results"]) >= 1


def test_subscriber_failure_does_not_crash_broker():
    broker = InMemoryBroker()

    def broken_handler(event):
        raise RuntimeError("subscriber down")

    broker.subscribe(IMAGE_SUBMITTED, broken_handler)
    broker.publish(Event.create(IMAGE_SUBMITTED, {"image_id": "img_3"}))

    assert len(broker.dead_letters) == 1


def _test_dir(name: str) -> Path:
    root = Path("tests/tmp") / name
    root.mkdir(parents=True, exist_ok=True)
    for file in root.glob("*.json"):
        file.unlink()
    return root
