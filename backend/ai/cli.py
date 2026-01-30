#!/usr/bin/env python3
"""CLI for YouTube RAG pipeline operations."""

import argparse
import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def cmd_ingest(args):
    """Ingest a YouTube video."""
    from app.ingestion.pipeline import ingest_video

    print(f"\nIngesting: {args.url}")
    print(f"Process content: {args.process}")
    print(f"Languages: {args.languages}")
    print("-" * 50)

    result = ingest_video(
        url_or_id=args.url,
        process_content_flag=args.process,
        languages=args.languages,
    )

    print(f"\nResult:")
    print(f"  Video ID: {result.video_id}")
    print(f"  Status: {result.status.value}")

    if result.title:
        print(f"  Title: {result.title}")
    if result.channel:
        print(f"  Channel: {result.channel}")
    if result.extraction_method:
        print(f"  Extraction: {result.extraction_method.value}")

    print(f"  Raw chunks: {result.raw_chunks}")
    print(f"  Processed chunks: {result.processed_chunks}")

    if result.error:
        print(f"  Error: {result.error}")
        return 1

    print("\nIngestion completed successfully!")
    return 0


def cmd_search(args):
    """Search the RAG system."""
    from app.rag.vector_store import search
    from app.processing.processor import ContentType

    content_type = ContentType(args.type) if args.type else None

    print(f"\nSearching: {args.query}")
    print(f"Results: {args.k}")
    if args.type:
        print(f"Content type: {args.type}")
    print("-" * 50)

    results = search(args.query, k=args.k, content_type=content_type)

    if not results:
        print("\nNo results found.")
        return 0

    print(f"\nFound {len(results)} results:\n")

    for i, (doc, score) in enumerate(results, 1):
        print(f"[{i}] Score: {score:.4f}")
        if doc.metadata.get("title"):
            print(f"    Title: {doc.metadata['title']}")
        print(f"    Video: {doc.metadata.get('video_id', 'unknown')}")
        print(f"    Type: {doc.metadata.get('content_type', 'unknown')}")
        print(f"    Content: {doc.page_content[:200]}...")
        print()

    return 0


def cmd_query(args):
    """Query the RAG system."""
    from app.rag.chain import query
    from app.processing.processor import ContentType

    content_type = ContentType(args.type) if args.type else None

    print(f"\nQuestion: {args.question}")
    print("-" * 50)

    result = query(args.question, k=args.k, content_type=content_type)

    print(f"\nAnswer:\n{result.answer}")

    print(f"\n\nSources ({len(result.sources)}):")
    for i, src in enumerate(result.sources, 1):
        print(f"  [{i}] {src.get('title', 'Unknown')} ({src.get('video_id', '')})")

    return 0


def cmd_extract(args):
    """Extract content from YouTube without ingesting."""
    from app.youtube.extractor import extract_content

    print(f"\nExtracting: {args.url}")
    print("-" * 50)

    result = extract_content(args.url, languages=args.languages)

    if not result:
        print("\nExtraction failed!")
        return 1

    print(f"\nVideo ID: {result.video_id}")
    print(f"Method: {result.method.value}")

    if result.metadata:
        print(f"Title: {result.metadata.title}")
        print(f"Channel: {result.metadata.channel}")
        print(f"Duration: {result.metadata.duration}s")

    print(f"\nText length: {len(result.text)} chars")

    if args.output:
        with open(args.output, "w") as f:
            f.write(result.text)
        print(f"Saved to: {args.output}")
    else:
        print(f"\nContent preview:\n{result.text[:500]}...")

    return 0


def main():
    parser = argparse.ArgumentParser(
        description="YouTube RAG Pipeline CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # ingest command
    ingest_parser = subparsers.add_parser("ingest", help="Ingest a YouTube video")
    ingest_parser.add_argument("url", help="YouTube URL or video ID")
    ingest_parser.add_argument(
        "--no-process",
        dest="process",
        action="store_false",
        help="Skip content processing (raw only)",
    )
    ingest_parser.add_argument(
        "--languages",
        nargs="+",
        default=["en", "ko"],
        help="Preferred languages (default: en ko)",
    )
    ingest_parser.set_defaults(func=cmd_ingest)

    # search command
    search_parser = subparsers.add_parser("search", help="Search the RAG system")
    search_parser.add_argument("query", help="Search query")
    search_parser.add_argument(
        "-k", type=int, default=5, help="Number of results (default: 5)"
    )
    search_parser.add_argument(
        "--type",
        choices=["raw", "processed"],
        help="Filter by content type",
    )
    search_parser.set_defaults(func=cmd_search)

    # query command
    query_parser = subparsers.add_parser("query", help="Ask a question")
    query_parser.add_argument("question", help="Question to ask")
    query_parser.add_argument(
        "-k", type=int, default=3, help="Number of sources (default: 3)"
    )
    query_parser.add_argument(
        "--type",
        choices=["raw", "processed"],
        help="Filter by content type",
    )
    query_parser.set_defaults(func=cmd_query)

    # extract command
    extract_parser = subparsers.add_parser(
        "extract", help="Extract content without ingesting"
    )
    extract_parser.add_argument("url", help="YouTube URL or video ID")
    extract_parser.add_argument(
        "--languages",
        nargs="+",
        default=["en", "ko"],
        help="Preferred languages (default: en ko)",
    )
    extract_parser.add_argument(
        "-o", "--output", help="Save extracted text to file"
    )
    extract_parser.set_defaults(func=cmd_extract)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
