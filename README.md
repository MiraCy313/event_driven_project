# Event-Driven Image Annotation and Retrieval System

Minimal Python project for the EC530 event-driven image annotation assignment.

The project simulates the AI parts. It focuses on service boundaries, Redis-style
topics, event contracts, document-style annotation storage, FAISS vector indexing,
and tests.

## Components

- `UploadService`: publishes `image.submitted`
- `InferenceService`: subscribes to `image.submitted`, simulates object detection, publishes `inference.completed`
- `AnnotationService`: subscribes to `inference.completed`, owns the document database, publishes `annotation.stored`
- `EmbeddingService`: subscribes to `inference.completed`, simulates object embeddings, publishes `embedding.created`
- `VectorIndexService`: subscribes to `embedding.created`, owns the vector index
- `QueryService`: handles `query.submitted` and publishes `query.completed`
- `EventGenerator`: creates deterministic image events for tests and replay

The CLI does not access databases directly for upload or search. It uses services
and events.

## Topics

- `image.submitted`
- `inference.completed`
- `annotation.stored`
- `embedding.created`
- `query.submitted`
- `query.completed`

## Setup

The application uses Redis client support, FAISS, NumPy, and pytest.

If you want an isolated environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .[dev]
```

If `python` is not on PATH in the Codex workspace, use the bundled Python shown by
`load_workspace_dependencies`.

In this workspace, dependencies are available through `.pytestdeps` because the
bundled Python cannot write to the normal temporary pip folders.

## Redis

Copy `.env.example` to `.env` and fill in your Redis Cloud or local Redis values.
Do not commit `.env`.

Required values:

- `REDIS_HOST`
- `REDIS_PORT`
- `REDIS_USERNAME`
- `REDIS_PASSWORD`
- `REDIS_SSL`

## Run

Generate sample image events:

```powershell
python -m annotation_system.cli generate --count 3
```

Run with Redis pub-sub:

```powershell
python -m annotation_system.cli --broker redis generate --count 3
```

Upload one image:

```powershell
python -m annotation_system.cli upload img_100 data/images/img_100.jpg --source camera_A
```

Search by topic:

```powershell
python -m annotation_system.cli search car --top-k 3
```

Run with FAISS vector index:

```powershell
python -m annotation_system.cli --index faiss generate --count 3
python -m annotation_system.cli --index faiss search car --top-k 3
```

Runtime data is stored in:

- `data/db/documents.json`
- `data/db/vectors.json`
- `data/db/faiss.index`
- `data/db/faiss_metadata.json`

## Tests

```powershell
$env:PYTHONPATH=".pytestdeps;src"
.\.venv\Scripts\python -m pytest
```

The tests cover valid and malformed events, deterministic event generation,
idempotency for duplicate events, indexed search, and subscriber failure handling.

## Design Notes

The default CLI uses an in-memory broker and JSON vector index for offline work.
For the PDF requirements, run with `--broker redis` and `--index faiss`. The
document database is represented as JSON documents owned only by
`AnnotationService`, matching the required document model and service boundary.
