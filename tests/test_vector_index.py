import pytest

from annotation_system.vector_index import FaissVectorIndex, VectorIndex


def test_json_vector_index_returns_top_match():
    index = VectorIndex("tests/tmp/vector_index/vectors.json")
    index.add("obj_1", "img_1", "car", [1.0, 0.0, 0.0, 0.0])
    index.add("obj_2", "img_2", "person", [0.0, 1.0, 0.0, 0.0])

    results = index.search([1.0, 0.0, 0.0, 0.0], top_k=1)

    assert results[0]["object_id"] == "obj_1"


def test_faiss_vector_index_returns_top_match_when_available():
    pytest.importorskip("faiss")
    pytest.importorskip("numpy")
    index = FaissVectorIndex(
        "tests/tmp/faiss/faiss.index",
        "tests/tmp/faiss/metadata.json",
    )
    index.add("obj_1", "img_1", "car", [1.0, 0.0, 0.0, 0.0])
    index.add("obj_2", "img_2", "person", [0.0, 1.0, 0.0, 0.0])

    results = index.search([1.0, 0.0, 0.0, 0.0], top_k=1)

    assert results[0]["object_id"] == "obj_1"
