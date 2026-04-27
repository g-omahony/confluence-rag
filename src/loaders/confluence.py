"""Confluence page loader with image and table extraction."""

import os
import re
import warnings
from dataclasses import dataclass
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from atlassian import Confluence
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
from dotenv import load_dotenv
from langchain_community.document_loaders import ConfluenceLoader
from markdownify import markdownify as md

# Suppress XML parser warnings from markdownify (it works fine with XML)
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

load_dotenv()


@dataclass
class ImageData:
    """Extracted image data."""
    src: str  # Absolute URL
    alt: str
    context: str  # Surrounding paragraph text
    bytes: bytes


@dataclass
class TableData:
    """Extracted table data."""
    html: str
    caption: str
    index: int  # Position in page


@dataclass
class ConfluencePage:
    """Structured Confluence page data."""
    page_id: str
    title: str
    url: str
    space_key: str
    last_modified: str
    markdown_text: str
    images: list[ImageData]
    tables: list[TableData]


class ConfluencePageLoader:
    """Load Confluence pages with image and table extraction."""

    def __init__(self):
        """Initialize the loader with credentials from environment."""
        self.url = os.getenv("ATLASSIAN_URL")
        self.username = os.getenv("ATLASSIAN_USERNAME")
        self.api_token = os.getenv("ATLASSIAN_API_TOKEN")
        self.space_key = os.getenv("CONFLUENCE_SPACE_KEY")

        if not all([self.url, self.username, self.api_token, self.space_key]):
            raise ValueError(
                "Missing required environment variables: "
                "ATLASSIAN_URL, ATLASSIAN_USERNAME, ATLASSIAN_API_TOKEN, CONFLUENCE_SPACE_KEY"
            )

        # Initialize Confluence API client
        self.confluence = Confluence(
            url=self.url,
            username=self.username,
            password=self.api_token,
            cloud=True
        )

    def load_pages(self, page_ids: list[str] | None = None) -> list[ConfluencePage]:
        """Load Confluence pages by ID or all pages from the space.

        Args:
            page_ids: Optional list of specific page IDs to load.
                     If None, loads all pages from the configured space.

        Returns:
            List of structured ConfluencePage objects.
        """
        if page_ids:
            print(f"Loading {len(page_ids)} specific pages from space '{self.space_key}'...")
            pages = []
            for page_id in page_ids:
                try:
                    page = self._load_single_page(page_id)
                    pages.append(page)
                    print(f"  ✓ Loaded: {page.title} (ID: {page_id})")
                except Exception as e:
                    print(f"  ✗ Failed to load page {page_id}: {e}")
            return pages
        else:
            print(f"Loading all pages from space '{self.space_key}'...")
            # Use LangChain's ConfluenceLoader to get all page IDs from the space
            loader = ConfluenceLoader(
                url=self.url,
                username=self.username,
                api_key=self.api_token,
                space_key=self.space_key,
            )
            # Get all page IDs from the space
            all_page_ids = self._get_all_page_ids_from_space()
            print(f"Found {len(all_page_ids)} pages in space")
            return self.load_pages(all_page_ids)

    def _get_all_page_ids_from_space(self) -> list[str]:
        """Get all page IDs from the configured space."""
        page_ids = []
        start = 0
        limit = 50

        while True:
            results = self.confluence.get_all_pages_from_space(
                space=self.space_key,
                start=start,
                limit=limit,
                expand="version"
            )

            if not results:
                break

            page_ids.extend([page["id"] for page in results])

            if len(results) < limit:
                break

            start += limit

        return page_ids

    def _load_single_page(self, page_id: str) -> ConfluencePage:
        """Load a single Confluence page with full content extraction.

        Args:
            page_id: The Confluence page ID.

        Returns:
            ConfluencePage with extracted content, images, and tables.
        """
        # Get page content with body and version info
        page = self.confluence.get_page_by_id(
            page_id=page_id,
            expand="body.storage,version,space"
        )

        page_id_str = str(page["id"])
        title = page["title"]
        space_key = page["space"]["key"]
        last_modified = page["version"]["when"]

        # Construct page URL - Confluence API returns webui without /wiki/ prefix
        webui_path = page["_links"]["webui"]
        if not webui_path.startswith("/wiki/"):
            webui_path = "/wiki" + webui_path
        page_url = urljoin(self.url, webui_path)

        # Get HTML content
        html_content = page["body"]["storage"]["value"]

        # Parse HTML (Confluence storage format is XML-based, but lxml handles it better)
        soup = BeautifulSoup(html_content, "lxml")

        # Extract images (pass page_id for attachment downloads)
        images = self._extract_images(soup, page_url, page_id)

        # Extract tables
        tables = self._extract_tables(soup)

        # Convert to markdown, preserving structure
        # Remove tables from soup before conversion (we'll handle them separately)
        soup_copy = BeautifulSoup(html_content, "lxml")
        for idx, table in enumerate(soup_copy.find_all("table")):
            # Replace table with placeholder
            placeholder = soup_copy.new_tag("p")
            placeholder.string = f"[TABLE_{idx}]"
            table.replace_with(placeholder)

        # Convert to markdown
        markdown_text = md(str(soup_copy), heading_style="ATX")

        # Clean up markdown
        markdown_text = self._clean_markdown(markdown_text)

        return ConfluencePage(
            page_id=page_id_str,
            title=title,
            url=page_url,
            space_key=space_key,
            last_modified=last_modified,
            markdown_text=markdown_text,
            images=images,
            tables=tables
        )

    def _extract_images(self, soup: BeautifulSoup, base_url: str, page_id: str) -> list[ImageData]:
        """Extract images from Confluence storage format.

        Confluence uses custom <ac:image> tags with <ri:attachment> references.

        Args:
            soup: BeautifulSoup parsed XML (Confluence storage format).
            base_url: Base URL for the page.
            page_id: Page ID for fetching attachments.

        Returns:
            List of ImageData objects with downloaded image bytes.
        """
        images = []

        # Confluence uses <ac:image> tags with nested <ri:attachment> for attachments
        # Using lxml parser, these namespace-prefixed tags are treated as regular tag names
        for ac_image in soup.find_all("ac:image"):
            # Get alt text from ac:alt attribute
            alt = ac_image.get("ac:alt", "")

            # Find the attachment reference
            ri_attachment = ac_image.find("ri:attachment")
            if not ri_attachment:
                continue

            # Get filename
            filename = ri_attachment.get("ri:filename")
            if not filename:
                continue

            # Get surrounding context
            context = self._get_image_context(ac_image)

            # Download the attachment
            try:
                print(f"    Downloading attachment: {filename}")
                image_bytes = self._download_attachment(page_id, filename)

                # Build URL for reference
                attachment_url = f"{base_url}?preview=/attachments/{page_id}/{filename}"

                images.append(ImageData(
                    src=attachment_url,
                    alt=alt,
                    context=context,
                    bytes=image_bytes
                ))
                print(f"    ✓ Downloaded {filename} ({len(image_bytes)} bytes)")
            except Exception as e:
                print(f"    ⚠️  Failed to download attachment {filename}: {e}")
                continue

        # Also check for standard <img> tags (in case there are embedded images)
        for img in soup.find_all("img"):
            src = img.get("src", "")
            if not src:
                continue

            # Resolve to absolute URL
            if src.startswith("/"):
                absolute_url = urljoin(self.url, src)
            elif src.startswith("http"):
                absolute_url = src
            else:
                absolute_url = urljoin(base_url, src)

            # Get alt text
            alt = img.get("alt", "")

            # Get surrounding context
            context = self._get_image_context(img)

            # Download image bytes
            try:
                print(f"    Downloading image: {absolute_url}")
                image_bytes = self._download_image(absolute_url)
                images.append(ImageData(
                    src=absolute_url,
                    alt=alt,
                    context=context,
                    bytes=image_bytes
                ))
                print(f"    ✓ Downloaded ({len(image_bytes)} bytes)")
            except Exception as e:
                print(f"    ⚠️  Failed to download image {absolute_url}: {e}")
                continue

        return images

    def _get_image_context(self, img_tag: Any) -> str:
        """Extract text context surrounding an image.

        Args:
            img_tag: BeautifulSoup image tag.

        Returns:
            Surrounding text context.
        """
        context_parts = []

        # Get parent paragraph or div
        parent = img_tag.find_parent(["p", "div", "td", "li"])
        if parent:
            text = parent.get_text(strip=True)
            if text and len(text) > 10:  # Meaningful text
                context_parts.append(text)

        # Get preceding sibling paragraph
        prev_sibling = img_tag.find_previous_sibling(["p", "h1", "h2", "h3"])
        if prev_sibling:
            text = prev_sibling.get_text(strip=True)
            if text and len(text) > 10:
                context_parts.insert(0, text)

        return " ".join(context_parts)[:500]  # Limit context length

    def _download_image(self, url: str) -> bytes:
        """Download image with authentication.

        Args:
            url: Image URL.

        Returns:
            Image bytes.
        """
        response = requests.get(
            url,
            auth=(self.username, self.api_token),
            timeout=30
        )
        response.raise_for_status()
        return response.content

    def _download_attachment(self, page_id: str, filename: str) -> bytes:
        """Download a Confluence page attachment.

        Args:
            page_id: The page ID.
            filename: The attachment filename.

        Returns:
            Attachment bytes.
        """
        # Get all attachments for the page
        attachments = self.confluence.get_attachments_from_content(page_id)

        # Find the specific attachment by filename
        attachment_id = None

        if attachments and "results" in attachments:
            for att in attachments["results"]:
                if att.get("title") == filename:
                    attachment_id = att["id"]
                    break

        if not attachment_id:
            raise ValueError(f"Attachment '{filename}' not found on page {page_id}")

        # For Confluence Cloud, construct the proper download URL
        # The correct path is /wiki/rest/api/content/{pageId}/child/attachment/{attachmentId}/download
        download_url = f"{self.url}/wiki/rest/api/content/{page_id}/child/attachment/{attachment_id}/download"

        # Download the attachment
        response = requests.get(
            download_url,
            auth=(self.username, self.api_token),
            timeout=30,
            allow_redirects=True
        )
        response.raise_for_status()
        return response.content

    def _extract_tables(self, soup: BeautifulSoup) -> list[TableData]:
        """Extract tables from HTML content.

        Args:
            soup: BeautifulSoup parsed HTML.

        Returns:
            List of TableData objects.
        """
        tables = []

        for idx, table in enumerate(soup.find_all("table")):
            # Get table caption if available
            caption = ""

            # Check for caption element
            caption_elem = table.find("caption")
            if caption_elem:
                caption = caption_elem.get_text(strip=True)

            # Check for preceding heading
            if not caption:
                prev_heading = table.find_previous(["h1", "h2", "h3", "h4"])
                if prev_heading:
                    caption = prev_heading.get_text(strip=True)

            tables.append(TableData(
                html=str(table),
                caption=caption or f"Table {idx + 1}",
                index=idx
            ))

        return tables

    def _clean_markdown(self, markdown: str) -> str:
        """Clean up converted markdown.

        Args:
            markdown: Raw markdown text.

        Returns:
            Cleaned markdown.
        """
        # Remove excessive blank lines
        markdown = re.sub(r'\n{3,}', '\n\n', markdown)

        # Remove Confluence-specific macros that didn't convert well
        markdown = re.sub(r'<ac:.*?>', '', markdown)
        markdown = re.sub(r'</ac:.*?>', '', markdown)

        # Trim
        markdown = markdown.strip()

        return markdown


def load_confluence_pages() -> list[ConfluencePage]:
    """Load Confluence pages based on environment configuration.

    Returns:
        List of ConfluencePage objects.
    """
    loader = ConfluencePageLoader()

    # Check if specific page IDs are configured
    page_ids_str = os.getenv("CONFLUENCE_PAGE_IDS", "").strip()
    if page_ids_str:
        page_ids = [pid.strip() for pid in page_ids_str.split(",") if pid.strip()]
        return loader.load_pages(page_ids)
    else:
        return loader.load_pages(None)
