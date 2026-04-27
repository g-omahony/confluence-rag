"""Test script for image captioning.

This loads one Confluence page and captions its images.

Usage:
    python test_captioning.py
"""

import os
from dotenv import load_dotenv
from src.loaders.confluence import load_confluence_pages
from src.processing.captioning import caption_images, splice_captions_into_markdown

load_dotenv()


def main():
    print("Testing Image Captioning")
    print("=" * 70)

    # Check API key
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("❌ ANTHROPIC_API_KEY not set in .env file")
        return

    print("✓ Anthropic API key found")

    # Load pages
    print("\nLoading Confluence pages...")
    print("-" * 70)

    try:
        pages = load_confluence_pages()

        if not pages:
            print("❌ No pages loaded. Check your Confluence configuration.")
            return

        print(f"✓ Loaded {len(pages)} page(s)")

        # Find a page with images
        page_with_images = None
        for page in pages:
            if page.images:
                page_with_images = page
                break

        if not page_with_images:
            print("\n⚠️  No images found in any loaded pages.")
            print("   The captioning system is ready, but there are no images to test.")
            print("   Try loading a page that contains images.")
            return

        # Test captioning
        print("\n" + "=" * 70)
        print(f"Testing captioning on: {page_with_images.title}")
        print(f"Found {len(page_with_images.images)} image(s)")
        print("=" * 70)

        # Caption the images
        captions = caption_images(page_with_images.images, verbose=True)

        # Show results
        print("\n" + "=" * 70)
        print("CAPTION RESULTS")
        print("=" * 70)

        for i, image in enumerate(page_with_images.images, 1):
            caption = captions.get(image.src, "[No caption]")
            print(f"\nImage {i}:")
            print(f"  URL: {image.src}")
            print(f"  Alt text: {image.alt or '(none)'}")
            print(f"  Context: {image.context[:100]}..." if len(image.context) > 100 else f"  Context: {image.context}")
            print(f"  Size: {len(image.bytes)} bytes")
            print(f"\n  CAPTION:")
            print(f"  {caption}")
            print("-" * 70)

        # Test splicing into markdown
        print("\n" + "=" * 70)
        print("MARKDOWN WITH CAPTIONS")
        print("=" * 70)

        enhanced_markdown = splice_captions_into_markdown(
            page_with_images.markdown_text,
            page_with_images.images,
            captions
        )

        # Show the last part with image captions
        lines = enhanced_markdown.split("\n")
        if len(lines) > 50:
            print("\n... (showing last 50 lines) ...\n")
            print("\n".join(lines[-50:]))
        else:
            print(enhanced_markdown)

        print("\n" + "=" * 70)
        print("✓ Captioning test completed successfully!")
        print("=" * 70)

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
