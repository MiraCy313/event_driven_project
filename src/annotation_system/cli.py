from __future__ import annotations

import argparse
import json

from .broker import InMemoryBroker, RedisBroker
from .config import redis_config
from .document_db import DocumentDB
from .generator import EventGenerator
from .services import UploadService, register_pipeline
from .vector_index import FaissVectorIndex, VectorIndex


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Event-driven image annotation system")
    parser.add_argument("--broker", choices=["memory", "redis"], default="memory")
    parser.add_argument("--index", choices=["json", "faiss"], default="json")
    subparsers = parser.add_subparsers(dest="command", required=True)

    upload = subparsers.add_parser("upload")
    upload.add_argument("image_id")
    upload.add_argument("path")
    upload.add_argument("--source", default="cli")

    generate = subparsers.add_parser("generate")
    generate.add_argument("--count", type=int, default=3)
    generate.add_argument("--seed", type=int, default=530)

    search = subparsers.add_parser("search")
    search.add_argument("text")
    search.add_argument("--top-k", type=int, default=3)

    return parser


def main() -> None:
    args = build_parser().parse_args()
    broker = build_broker(args.broker)
    document_db = DocumentDB()
    vector_index = build_index(args.index)
    query_service = register_pipeline(broker, document_db, vector_index)
    upload_service = UploadService(broker)

    if args.command == "upload":
        upload_service.submit(args.image_id, args.path, args.source)
        print(f"submitted {args.image_id}")
    elif args.command == "generate":
        generator = EventGenerator(seed=args.seed)
        for event in generator.image_events(args.count):
            broker.publish(event)
        print(f"generated {args.count} image events")
    elif args.command == "search":
        result = query_service.search(args.text, args.top_k)
        print(json.dumps(result, indent=2))


def build_broker(name: str):
    if name == "redis":
        return RedisBroker(**redis_config())
    return InMemoryBroker()


def build_index(name: str):
    if name == "faiss":
        return FaissVectorIndex()
    return VectorIndex()


if __name__ == "__main__":
    main()
