"""Heading-aware chunking for markdown content."""

from typing import NamedTuple

from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

import config


class Chunk(NamedTuple):
    """A chunk of text ready for indexing."""
    text: str
    metadata: dict


def chunk_markdown(
    markdown: str,
    page_id: str,
    page_title: str,
    page_url: str,
    space_key: str,
    last_modified: str,
) -> list[Chunk]:
    """Chunk markdown text while preserving heading structure.

    Uses a two-pass approach:
    1. Split on markdown headers to preserve section structure
    2. Further split large sections by character count

    Args:
        markdown: Markdown text to chunk.
        page_id: Source page ID.
        page_title: Source page title.
        page_url: Source page URL.
        space_key: Confluence space key.
        last_modified: Last modified timestamp.

    Returns:
        List of Chunk objects with text and metadata.
    """
    if not markdown or not markdown.strip():
        return []

    # First pass: Split by headers to preserve structure
    header_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=config.MARKDOWN_HEADERS_TO_SPLIT_ON,
        strip_headers=False  # Keep headers in the content
    )

    header_splits = header_splitter.split_text(markdown)

    # Second pass: Split large sections by character count
    # Using ~4 chars per token as approximation
    char_chunk_size = config.CHUNK_SIZE * 4
    char_chunk_overlap = config.CHUNK_OVERLAP * 4

    character_splitter = RecursiveCharacterTextSplitter(
        chunk_size=char_chunk_size,
        chunk_overlap=char_chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks = []

    for header_split in header_splits:
        # Extract heading metadata from the header split
        heading_metadata = header_split.metadata if hasattr(header_split, 'metadata') else {}

        # Build heading path from the metadata
        heading_path = _build_heading_path(heading_metadata)

        # Get the content
        content = header_split.page_content if hasattr(header_split, 'page_content') else str(header_split)

        # Further split if content is too large
        sub_chunks = character_splitter.split_text(content)

        for sub_chunk in sub_chunks:
            # Skip empty chunks
            if not sub_chunk.strip():
                continue

            # Build full metadata
            metadata = {
                "page_id": page_id,
                "page_title": page_title,
                "page_url": page_url,
                "space_key": space_key,
                "last_modified": last_modified,
                "heading_path": heading_path,
                "chunk_type": "prose",
            }

            # Add individual heading levels for filtering
            if heading_metadata:
                for key, value in heading_metadata.items():
                    if key.startswith("Header"):
                        metadata[key.lower()] = value

            chunks.append(Chunk(text=sub_chunk, metadata=metadata))

    return chunks


def _build_heading_path(heading_metadata: dict) -> str:
    """Build a heading path from metadata.

    Args:
        heading_metadata: Dictionary with Header 1, Header 2, Header 3, etc.

    Returns:
        Heading path string like "Deployment > Staging > Rollback"
    """
    path_parts = []

    # Check for headers in order (Header 1, Header 2, Header 3, etc.)
    for i in range(1, 10):  # Support up to H9
        header_key = f"Header {i}"
        if header_key in heading_metadata:
            path_parts.append(heading_metadata[header_key])
        else:
            # Stop when we hit a missing level
            break

    if path_parts:
        return " > ".join(path_parts)
    else:
        return "(root)"


def chunk_page_content(
    page_markdown: str,
    page_id: str,
    page_title: str,
    page_url: str,
    space_key: str,
    last_modified: str,
    verbose: bool = False
) -> list[Chunk]:
    """Chunk a Confluence page's markdown content.

    This is the main entry point for chunking a page.

    Args:
        page_markdown: The page's markdown content.
        page_id: Page ID.
        page_title: Page title.
        page_url: Page URL.
        space_key: Confluence space key.
        last_modified: Last modified timestamp.
        verbose: Print progress messages.

    Returns:
        List of Chunk objects.
    """
    if verbose:
        print(f"  Chunking markdown ({len(page_markdown)} chars)...")

    chunks = chunk_markdown(
        page_markdown,
        page_id,
        page_title,
        page_url,
        space_key,
        last_modified
    )

    if verbose:
        print(f"    ✓ Created {len(chunks)} chunks")

        # Show heading distribution
        heading_counts = {}
        for chunk in chunks:
            heading = chunk.metadata.get("heading_path", "(root)")
            heading_counts[heading] = heading_counts.get(heading, 0) + 1

        if heading_counts:
            print(f"    Heading distribution:")
            for heading, count in sorted(heading_counts.items())[:5]:
                preview = heading[:60] + "..." if len(heading) > 60 else heading
                print(f"      - {preview}: {count} chunks")
            if len(heading_counts) > 5:
                print(f"      ... and {len(heading_counts) - 5} more headings")

    return chunks


def estimate_token_count(text: str) -> int:
    """Estimate token count from text.

    Uses ~4 characters per token as a rough approximation.

    Args:
        text: Text to estimate.

    Returns:
        Estimated token count.
    """
    return len(text) // 4
