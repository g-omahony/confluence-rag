"""Confluence ingestion entry point.

Usage:
    python ingest.py
"""

import os
from dotenv import load_dotenv
from langchain_core.documents import Document

from src.loaders.confluence import load_confluence_pages
from src.processing.captioning import caption_images, splice_captions_into_markdown
from src.processing.tables import process_all_tables
from src.processing.chunking import chunk_page_content
from src.indexing.vectorstore import reset_collection, index_documents, get_collection_stats

load_dotenv()


def main():
    """Run the complete ingestion pipeline."""
    print("\n" + "=" * 70)
    print("CONFLUENCE RAG INGESTION PIPELINE")
    print("=" * 70)

    # Step 1: Load pages from Confluence
    print("\n" + "=" * 70)
    print("Step 1: Loading Confluence Pages")
    print("=" * 70)

    try:
        pages = load_confluence_pages()
    except Exception as e:
        print(f"\n❌ Failed to load pages: {e}")
        import traceback
        traceback.print_exc()
        return

    if not pages:
        print("\n❌ No pages loaded. Check your .env configuration:")
        print("   - CONFLUENCE_SPACE_KEY")
        print("   - CONFLUENCE_PAGE_IDS (optional)")
        return

    print(f"\n✓ Loaded {len(pages)} page(s)")

    # Step 2: Process each page
    print("\n" + "=" * 70)
    print("Step 2: Processing Pages")
    print("=" * 70)

    all_documents = []
    total_images_captioned = 0
    total_table_rows = 0
    total_prose_chunks = 0

    for i, page in enumerate(pages, 1):
        print(f"\n[{i}/{len(pages)}] Processing: {page.title}")
        print("-" * 70)

        try:
            # 2a: Caption images
            if page.images:
                print(f"  Captioning {len(page.images)} image(s)...")
                captions = caption_images(page.images, verbose=False)
                total_images_captioned += len(captions)

                # Splice captions into markdown
                enhanced_markdown = splice_captions_into_markdown(
                    page.markdown_text,
                    page.images,
                    captions
                )
                print(f"    ✓ Captioned {len(captions)} images")
            else:
                enhanced_markdown = page.markdown_text

            # 2b: Process tables into row documents
            if page.tables:
                print(f"  Processing {len(page.tables)} table(s)...")
                table_rows = process_all_tables(
                    page.tables,
                    page.page_id,
                    page.title,
                    page.url,
                    verbose=False
                )

                # Convert table rows to LangChain Documents
                for row in table_rows:
                    doc = Document(
                        page_content=row.text,
                        metadata=row.metadata
                    )
                    all_documents.append(doc)

                total_table_rows += len(table_rows)
                print(f"    ✓ Extracted {len(table_rows)} table rows")

            # 2c: Chunk the prose
            print(f"  Chunking prose ({len(enhanced_markdown)} chars)...")
            prose_chunks = chunk_page_content(
                enhanced_markdown,
                page.page_id,
                page.title,
                page.url,
                page.space_key,
                page.last_modified,
                verbose=False
            )

            # Convert prose chunks to LangChain Documents
            for chunk in prose_chunks:
                doc = Document(
                    page_content=chunk.text,
                    metadata=chunk.metadata
                )
                all_documents.append(doc)

            total_prose_chunks += len(prose_chunks)
            print(f"    ✓ Created {len(prose_chunks)} prose chunks")

            print(f"  ✓ Page complete: {len(prose_chunks)} chunks + {len(table_rows) if page.tables else 0} table rows")

        except Exception as e:
            print(f"  ✗ Failed to process page: {e}")
            import traceback
            traceback.print_exc()
            continue

    # Step 3: Reset collection
    print("\n" + "=" * 70)
    print("Step 3: Preparing Vector Store")
    print("=" * 70)

    # Check if collection exists
    stats = get_collection_stats()
    if stats.get('total_documents', 0) > 0:
        print(f"\nExisting collection found with {stats['total_documents']} documents")
        reset_success = reset_collection(confirm=True)
        if not reset_success:
            print("\n❌ Ingestion cancelled")
            return
    else:
        print("\nNo existing collection found, creating new one...")

    # Step 4: Index all documents
    print("\n" + "=" * 70)
    print("Step 4: Indexing Documents")
    print("=" * 70)

    print(f"\nIndexing {len(all_documents)} total documents...")
    print(f"  - Prose chunks: {total_prose_chunks}")
    print(f"  - Table rows: {total_table_rows}")

    try:
        indexed_count = index_documents(all_documents, verbose=True)
    except Exception as e:
        print(f"\n❌ Failed to index documents: {e}")
        import traceback
        traceback.print_exc()
        return

    # Step 5: Summary
    print("\n" + "=" * 70)
    print("INGESTION SUMMARY")
    print("=" * 70)

    print(f"\n✓ Pages processed: {len(pages)}")
    print(f"✓ Images captioned: {total_images_captioned}")
    print(f"✓ Table rows indexed: {total_table_rows}")
    print(f"✓ Prose chunks indexed: {total_prose_chunks}")
    print(f"✓ Total documents indexed: {indexed_count}")

    # Get final stats
    final_stats = get_collection_stats()
    print(f"\nCollection: {final_stats.get('collection_name')}")
    print(f"Total documents in store: {final_stats.get('total_documents')}")
    print(f"Embedding model: {final_stats.get('embedding_model')}")

    if 'chunk_types' in final_stats:
        print(f"\nDocument types:")
        for chunk_type, count in final_stats['chunk_types'].items():
            print(f"  {chunk_type}: {count}")

    print("\n" + "=" * 70)
    print("✓ INGESTION COMPLETE")
    print("=" * 70)
    print("\nNext steps:")
    print("  1. Run the Chainlit UI: chainlit run app.py")
    print("  2. Or test search: python -c \"from src.indexing import search_documents; print(search_documents('your query'))\"")
    print()


if __name__ == "__main__":
    main()
