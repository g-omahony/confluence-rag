"""Test script for Confluence loader.

Usage:
    python test_loader.py
"""

import os
from dotenv import load_dotenv
from src.loaders.confluence import load_confluence_pages

load_dotenv()


def main():
    print("Testing Confluence Loader")
    print("=" * 60)

    # Check environment
    required_vars = [
        "ATLASSIAN_URL",
        "ATLASSIAN_USERNAME",
        "ATLASSIAN_API_TOKEN",
        "CONFLUENCE_SPACE_KEY"
    ]

    missing = [var for var in required_vars if not os.getenv(var)]
    if missing:
        print(f"❌ Missing environment variables: {', '.join(missing)}")
        print("Please update your .env file")
        return

    print("✓ Environment variables configured")
    print(f"  Space: {os.getenv('CONFLUENCE_SPACE_KEY')}")

    page_ids = os.getenv("CONFLUENCE_PAGE_IDS", "").strip()
    if page_ids:
        print(f"  Page IDs: {page_ids}")
    else:
        print("  Mode: Loading all pages from space")

    print("\nLoading pages...")
    print("-" * 60)

    try:
        pages = load_confluence_pages()

        print(f"\n✓ Successfully loaded {len(pages)} page(s)")
        print("=" * 60)

        for page in pages:
            print(f"\nPage: {page.title}")
            print(f"  ID: {page.page_id}")
            print(f"  URL: {page.url}")
            print(f"  Space: {page.space_key}")
            print(f"  Last Modified: {page.last_modified}")
            print(f"  Markdown length: {len(page.markdown_text)} chars")
            print(f"  Images: {len(page.images)}")
            print(f"  Tables: {len(page.tables)}")

            if page.images:
                print("\n  Image details:")
                for i, img in enumerate(page.images, 1):
                    print(f"    {i}. {img.src}")
                    print(f"       Alt: {img.alt or '(none)'}")
                    print(f"       Context: {img.context[:100]}..." if len(img.context) > 100 else f"       Context: {img.context}")
                    print(f"       Size: {len(img.bytes)} bytes")

            if page.tables:
                print("\n  Table details:")
                for i, table in enumerate(page.tables, 1):
                    print(f"    {i}. {table.caption}")

            # Show first 500 chars of markdown
            print(f"\n  Markdown preview:")
            preview = page.markdown_text[:500]
            print("  " + preview.replace("\n", "\n  "))
            if len(page.markdown_text) > 500:
                print("  ...")

        print("\n" + "=" * 60)
        print("✓ Test completed successfully")

    except Exception as e:
        print(f"\n❌ Error loading pages: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
