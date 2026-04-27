"""Test script for table processing.

This loads Confluence pages and processes their tables.

Usage:
    python test_tables.py
"""

import os
from dotenv import load_dotenv
from src.loaders.confluence import load_confluence_pages
from src.processing.tables import process_all_tables

load_dotenv()


def main():
    print("Testing Table Processing")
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

        # Find a page with tables
        page_with_tables = None
        for page in pages:
            if page.tables:
                page_with_tables = page
                break

        if not page_with_tables:
            print("\n⚠️  No tables found in any loaded pages.")
            print("   The table processing system is ready, but there are no tables to test.")
            print("   Try loading a page that contains tables.")
            return

        # Test table processing
        print("\n" + "=" * 70)
        print(f"Testing table processing on: {page_with_tables.title}")
        print(f"Found {len(page_with_tables.tables)} table(s)")
        print("=" * 70)

        # Process the tables
        table_rows = process_all_tables(
            page_with_tables.tables,
            page_with_tables.page_id,
            page_with_tables.title,
            page_with_tables.url,
            verbose=True
        )

        # Show results
        print("\n" + "=" * 70)
        print("TABLE ROW SERIALIZATION RESULTS")
        print("=" * 70)

        print(f"\nTotal rows extracted: {len(table_rows)}")

        for i, row in enumerate(table_rows[:10], 1):  # Show first 10 rows
            print(f"\nRow {i}:")
            print(f"  Text: {row.text}")
            print(f"  Metadata:")
            for key, value in row.metadata.items():
                print(f"    {key}: {value}")
            print("-" * 70)

        if len(table_rows) > 10:
            print(f"\n... and {len(table_rows) - 10} more rows")

        print("\n" + "=" * 70)
        print("✓ Table processing test completed successfully!")
        print("=" * 70)

        # Show breakdown by table
        print("\nBreakdown by table:")
        table_counts = {}
        for row in table_rows:
            table_idx = row.metadata["source_table_index"]
            table_caption = row.metadata["table_caption"]
            key = f"Table {table_idx}: {table_caption}"
            table_counts[key] = table_counts.get(key, 0) + 1

        for table_desc, count in table_counts.items():
            print(f"  {table_desc}: {count} rows")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
