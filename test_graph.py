"""Test script for the retrieval graph.

This tests the complete retrieve → rerank → answer pipeline.

Usage:
    python test_graph.py
"""

from src.graph import query
from src.indexing.vectorstore import get_collection_stats


def main():
    print("Testing Retrieval Graph")
    print("=" * 70)

    # Check if we have indexed data
    stats = get_collection_stats()
    if stats.get('total_documents', 0) == 0:
        print("\n❌ No documents in the vector store.")
        print("   Please run: python ingest.py")
        return

    print(f"\n✓ Vector store ready with {stats['total_documents']} documents")

    # Test queries
    test_queries = [
        "What is eFax?",
        "How does command health work?",
        "How does DrFirst sync athlete data?",
        "How does C3Logix bulk export work?",
    ]

    print("\n" + "=" * 70)
    print("Running Test Queries")
    print("=" * 70)

    for i, question in enumerate(test_queries, 1):
        print(f"\n[Query {i}/{len(test_queries)}]")
        print("=" * 70)

        try:
            result = query(question)

            # Display answer
            print("\nANSWER:")
            print("-" * 70)
            print(result["answer"])

            # Display sources
            print("\nSOURCES:")
            print("-" * 70)
            if result["sources"]:
                for j, source in enumerate(result["sources"], 1):
                    print(f"\n{j}. {source['page_title']}")
                    print(f"   URL: {source['page_url']}")
                    if source.get('heading_paths'):
                        for heading in source['heading_paths']:
                            if heading and heading != "(root)":
                                print(f"   Section: {heading}")
                    print(f"   Type: {source['chunk_type']}")
            else:
                print("No sources found")

            print("\n" + "=" * 70)

        except Exception as e:
            print(f"\n✗ Query failed: {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "=" * 70)
    print("✓ Graph testing complete!")
    print("=" * 70)


if __name__ == "__main__":
    main()
