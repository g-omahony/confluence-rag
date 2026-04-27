"""Test script for vector store indexing.

This creates a small test index with sample documents.

Usage:
    python test_vectorstore.py
"""

from langchain_core.documents import Document
from src.indexing.vectorstore import (
    reset_collection,
    index_documents,
    get_collection_stats,
    search_documents,
)


def main():
    print("Testing Vector Store")
    print("=" * 70)

    # Create some test documents
    test_docs = [
        Document(
            page_content="The deployment process requires running tests before pushing to production.",
            metadata={
                "page_id": "test1",
                "page_title": "Deployment Guide",
                "page_url": "https://test.com/1",
                "space_key": "TEST",
                "chunk_type": "prose",
                "heading_path": "Operations > Deployment",
            }
        ),
        Document(
            page_content="To configure the database, update the connection string in the config file.",
            metadata={
                "page_id": "test2",
                "page_title": "Database Setup",
                "page_url": "https://test.com/2",
                "space_key": "TEST",
                "chunk_type": "prose",
                "heading_path": "Configuration > Database",
            }
        ),
        Document(
            page_content="From table: API Endpoints. Method: GET. Path: /api/users. Description: List all users.",
            metadata={
                "page_id": "test3",
                "page_title": "API Reference",
                "page_url": "https://test.com/3",
                "space_key": "TEST",
                "chunk_type": "table_row",
                "table_caption": "API Endpoints",
                "row_index": 0,
            }
        ),
    ]

    # Reset collection
    print("\n" + "=" * 70)
    print("Step 1: Reset Collection")
    print("=" * 70)

    success = reset_collection(confirm=False)
    if not success:
        print("Failed to reset collection")
        return

    # Index test documents
    print("\n" + "=" * 70)
    print("Step 2: Index Documents")
    print("=" * 70)

    print(f"\nIndexing {len(test_docs)} test documents...")
    count = index_documents(test_docs, verbose=True)
    print(f"\n✓ Successfully indexed {count} documents")

    # Get collection stats
    print("\n" + "=" * 70)
    print("Step 3: Collection Statistics")
    print("=" * 70)

    stats = get_collection_stats()
    print(f"\nCollection: {stats.get('collection_name')}")
    print(f"Total documents: {stats.get('total_documents')}")
    print(f"Embedding model: {stats.get('embedding_model')}")
    print(f"Persist directory: {stats.get('persist_directory')}")

    if 'chunk_types' in stats:
        print(f"\nChunk types:")
        for chunk_type, count in stats['chunk_types'].items():
            print(f"  {chunk_type}: {count}")

    if 'spaces' in stats:
        print(f"\nSpaces:")
        for space, count in stats['spaces'].items():
            print(f"  {space}: {count}")

    # Test search
    print("\n" + "=" * 70)
    print("Step 4: Test Search")
    print("=" * 70)

    queries = [
        "How do I deploy to production?",
        "database configuration",
        "list users API",
    ]

    for query in queries:
        print(f"\nQuery: '{query}'")
        results = search_documents(query, k=2)

        print(f"Found {len(results)} results:")
        for i, doc in enumerate(results, 1):
            preview = doc.page_content[:100] + "..." if len(doc.page_content) > 100 else doc.page_content
            print(f"\n  {i}. {preview}")
            print(f"     Page: {doc.metadata.get('page_title')}")
            print(f"     Type: {doc.metadata.get('chunk_type')}")
            print(f"     Heading: {doc.metadata.get('heading_path', 'N/A')}")

    print("\n" + "=" * 70)
    print("✓ Vector store test completed successfully!")
    print("=" * 70)

    print("\n💡 The test collection will be overwritten when you run the full ingestion.")
    print("   To keep test data, comment out the reset_collection() call in ingest.py")


if __name__ == "__main__":
    main()
