"""Image captioning using Claude vision models."""

import base64
import os
from typing import Optional

from anthropic import Anthropic
from dotenv import load_dotenv

from src.loaders.confluence import ImageData
import config

load_dotenv()


class ImageCaptioner:
    """Caption images using Claude vision models for better searchability."""

    def __init__(self, model: str = None):
        """Initialize the captioner.

        Args:
            model: Claude model name for vision captioning.
                  Defaults to config.VISION_MODEL.
        """
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY not set in environment")

        self.client = Anthropic(api_key=api_key)
        self.model = model or config.VISION_MODEL

    def caption_image(
        self,
        image_bytes: bytes,
        alt_text: str = "",
        context: str = "",
        media_type: str = "image/png"
    ) -> str:
        """Generate a detailed caption for an image.

        Args:
            image_bytes: Raw image bytes.
            alt_text: Alt text from the image tag (if available).
            context: Surrounding paragraph text for context.
            media_type: Image MIME type (default: image/png).
                       Common values: image/png, image/jpeg, image/gif, image/webp

        Returns:
            Generated caption text.
        """
        # Detect media type from image bytes if not specified
        if media_type == "image/png" and not self._is_png(image_bytes):
            media_type = self._detect_media_type(image_bytes)

        # Encode image to base64
        image_b64 = base64.standard_b64encode(image_bytes).decode("utf-8")

        # Build the user message with context
        user_message_parts = []

        # Add context if available
        if context or alt_text:
            context_text = "Context from the documentation:\n"
            if alt_text:
                context_text += f"- Alt text: {alt_text}\n"
            if context:
                context_text += f"- Surrounding text: {context}\n"
            context_text += "\nPlease describe this image in detail:"
            user_message_parts.append({
                "type": "text",
                "text": context_text
            })
        else:
            user_message_parts.append({
                "type": "text",
                "text": "Please describe this image in detail:"
            })

        # Add the image
        user_message_parts.append({
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": media_type,
                "data": image_b64,
            },
        })

        # Call Claude
        response = self.client.messages.create(
            model=self.model,
            max_tokens=500,
            temperature=0,
            system=self._get_system_prompt(),
            messages=[
                {
                    "role": "user",
                    "content": user_message_parts
                }
            ]
        )

        # Extract caption from response
        caption = response.content[0].text.strip()
        return caption

    def _get_system_prompt(self) -> str:
        """Get the system prompt for image captioning."""
        return (
            "You are describing an image from internal technical documentation "
            "so it can be found via text search. Describe what the image shows in detail. "
            "If it is a diagram, describe the components, their labels, and the relationships/arrows between them. "
            "If it is a screenshot, describe the UI, visible text, and what action or state it depicts. "
            "If it is a chart, describe the axes, data, and the conclusion it supports. "
            "Include terms an engineer would plausibly search for. "
            "Do not speculate about things not visible. "
            "Respond with the description only, no preamble."
        )

    def _is_png(self, image_bytes: bytes) -> bool:
        """Check if image bytes are PNG format."""
        return image_bytes[:8] == b'\x89PNG\r\n\x1a\n'

    def _detect_media_type(self, image_bytes: bytes) -> str:
        """Detect media type from image bytes.

        Args:
            image_bytes: Raw image bytes.

        Returns:
            MIME type string.
        """
        # Check magic bytes
        if image_bytes[:8] == b'\x89PNG\r\n\x1a\n':
            return "image/png"
        elif image_bytes[:2] == b'\xff\xd8':
            return "image/jpeg"
        elif image_bytes[:3] == b'GIF':
            return "image/gif"
        elif image_bytes[:4] == b'RIFF' and image_bytes[8:12] == b'WEBP':
            return "image/webp"
        else:
            # Default to PNG if unknown
            return "image/png"


def caption_images(images: list[ImageData], verbose: bool = True) -> dict[str, str]:
    """Caption multiple images.

    Args:
        images: List of ImageData objects to caption.
        verbose: Print progress messages.

    Returns:
        Dictionary mapping image src URLs to captions.
    """
    if not images:
        return {}

    captioner = ImageCaptioner()
    captions = {}

    if verbose:
        print(f"  Captioning {len(images)} images...")

    for i, image in enumerate(images, 1):
        try:
            if verbose:
                print(f"    [{i}/{len(images)}] Captioning: {image.src}")

            # Detect media type
            media_type = captioner._detect_media_type(image.bytes)

            caption = captioner.caption_image(
                image_bytes=image.bytes,
                alt_text=image.alt,
                context=image.context,
                media_type=media_type
            )

            captions[image.src] = caption

            if verbose:
                preview = caption[:100] + "..." if len(caption) > 100 else caption
                print(f"       ✓ {preview}")

        except Exception as e:
            if verbose:
                print(f"       ✗ Failed: {e}")
            # Store empty caption on failure
            captions[image.src] = f"[Image caption failed: {str(e)}]"

    return captions


def splice_captions_into_markdown(
    markdown: str,
    images: list[ImageData],
    captions: dict[str, str]
) -> str:
    """Splice image captions into markdown text.

    Replaces image references with captioned placeholders:
    ![alt](url) → [Image: <caption>] (source: url)

    Args:
        markdown: Original markdown text.
        images: List of ImageData objects.
        captions: Dictionary mapping image URLs to captions.

    Returns:
        Updated markdown with captions.
    """
    # This is a simple implementation that appends captions after paragraphs
    # A more sophisticated version would parse the markdown and insert at exact positions
    # For now, we'll just add captions at the end of sections where images appear

    # Build image caption blocks
    caption_blocks = []
    for image in images:
        caption = captions.get(image.src, "[Caption not available]")
        caption_block = f"\n[Image: {caption}] (source: {image.src})\n"
        caption_blocks.append(caption_block)

    # For simplicity in v1, append all image captions at the end
    # TODO: In v2, parse markdown and insert captions at actual image positions
    if caption_blocks:
        markdown += "\n\n## Images in this page\n\n"
        markdown += "\n".join(caption_blocks)

    return markdown
