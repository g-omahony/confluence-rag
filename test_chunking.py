"""Test script for markdown chunking.

This loads Confluence pages and chunks their content.

Usage:
    python test_chunking.py
"""

import os
from dotenv import load_dotenv
from src.loaders.confluence import load_confluence_pages
from src.processing.chunking import chunk_page_content, estimate_token_count

load_dotenv()


def main():
    print("Testing Markdown Chunking")
    print("=" * 70)

    # Load pages
    print("\nLoading Confluence pages...")
    print("-" * 70)

    try:
        pages = load_confluence_pages()

        if not pages:
            print("❌ No pages loaded. Check your Confluence configuration.")
            return

        print(f"✓ Loaded {len(pages)} page(s)")

        # Test chunking on the first page
        page = pages[0]

        print("\n" + "=" * 70)
        print(f"Testing chunking on: {page.title}")
        print(f"Markdown length: {len(page.markdown_text)} chars")
        print(f"Estimated tokens: {estimate_token_count(page.markdown_text)}")
        print("=" * 70)

        # Chunk the page
        chunks = chunk_page_content(
            page.markdown_text,
            page.page_id,
            page.title,
            page.url,
            page.space_key,
            page.last_modified,
            verbose=True
        )

        # Show results
        print("\n" + "=" * 70)
        print("CHUNKING RESULTS")
        print("=" * 70)

        print(f"\nTotal chunks: {len(chunks)}")

        # Show first 5 chunks
        for i, chunk in enumerate(chunks[:5], 1):
            print(f"\nChunk {i}:")
            print(f"  Length: {len(chunk.text)} chars (~{estimate_token_count(chunk.text)} tokens)")
            print(f"  Heading path: {chunk.metadata['heading_path']}")
            print(f"  Chunk type: {chunk.metadata['chunk_type']}")

            # Show text preview
            preview = chunk.text[:200].replace("\n", " ")
            if len(chunk.text) > 200:
                preview += "..."
            print(f"  Text preview: {preview}")
            print("-" * 70)

        if len(chunks) > 5:
            print(f"\n... and {len(chunks) - 5} more chunks")

        # Statistics
        print("\n" + "=" * 70)
        print("STATISTICS")
        print("=" * 70)

        chunk_sizes = [len(c.text) for c in chunks]
        chunk_tokens = [estimate_token_count(c.text) for c in chunks]

        print(f"\nChunk sizes (characters):")
        print(f"  Min: {min(chunk_sizes)}")
        print(f"  Max: {max(chunk_sizes)}")
        print(f"  Average: {sum(chunk_sizes) // len(chunk_sizes)}")

        print(f"\nChunk sizes (estimated tokens):")
        print(f"  Min: {min(chunk_tokens)}")
        print(f"  Max: {max(chunk_tokens)}")
        print(f"  Average: {sum(chunk_tokens) // len(chunk_tokens)}")

        # Unique headings
        unique_headings = set(c.metadata['heading_path'] for c in chunks)
        print(f"\nUnique heading paths: {len(unique_headings)}")
        for heading in sorted(unique_headings)[:10]:
            count = sum(1 for c in chunks if c.metadata['heading_path'] == heading)
            preview = heading[:60] + "..." if len(heading) > 60 else heading
            print(f"  {preview}: {count} chunks")
        if len(unique_headings) > 10:
            print(f"  ... and {len(unique_headings) - 10} more headings")

        print("\n" + "=" * 70)
        print("✓ Chunking test completed successfully!")
        print("=" * 70)

        # Test all pages summary
        print("\n" + "=" * 70)
        print("ALL PAGES SUMMARY")
        print("=" * 70)

        total_chunks = 0
        for p in pages:
            p_chunks = chunk_page_content(
                p.markdown_text,
                p.page_id,
                p.title,
                p.url,
                p.space_key,
                p.last_modified,
                verbose=False
            )
            total_chunks += len(p_chunks)
            print(f"  {p.title}: {len(p_chunks)} chunks")

        print(f"\nTotal chunks across all pages: {total_chunks}")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
