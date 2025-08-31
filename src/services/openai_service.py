"""
OpenAI API service for Vision-based text extraction.
"""

import base64
import logging
from io import BytesIO
from typing import Optional, Dict, Any

from PIL import Image
from openai import OpenAI

# Fix the import paths - config is at root level, not in src
from config.settings import Settings
from config.prompts import PromptManager

logger = logging.getLogger(__name__)


class OpenAIService:
    """Service for interacting with OpenAI's Vision API."""

    def __init__(self, api_key: Optional[str] = None, settings: Optional[Settings] = None):
        """
        Initialize the OpenAI service.

        Args:
            api_key: OpenAI API key (falls back to environment variable)
            settings: Configuration settings
        """
        self.settings = settings or Settings()
        self.api_key = api_key or self.settings.openai_api_key

        if not self.api_key:
            raise ValueError("OpenAI API key is required")

        self.client = OpenAI(api_key=self.api_key)
        self.prompt_manager = PromptManager()

        # Configuration
        self.model = self.settings.openai_model
        self.max_tokens = self.settings.max_tokens_per_request
        self.temperature = self.settings.temperature

    def image_to_markdown(
            self,
            image: Image.Image,
            page_number: int,
            context: str = "document"
    ) -> Optional[str]:
        """
        Convert an image to markdown using OpenAI Vision.

        Args:
            image: PIL Image object
            page_number: Page or slide number
            context: Context description for better prompting

        Returns:
            Markdown text or None if conversion fails
        """
        try:
            # Prepare the image
            base64_image = self._encode_image(image)

            # Get appropriate prompt
            system_prompt = self.prompt_manager.get_extraction_prompt(context)

            # Make API request
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": f"Convert page {page_number} to clean markdown format:"
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{base64_image}",
                                    "detail": "high"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=self.max_tokens,
                temperature=self.temperature
            )

            return response.choices[0].message.content

        except Exception as e:
            logger.error(f"OpenAI API error for page {page_number}: {e}")
            return None

    def _encode_image(self, image: Image.Image) -> str:
        """
        Encode a PIL Image to base64 string.

        Args:
            image: PIL Image object

        Returns:
            Base64 encoded string
        """
        # Optimize image for API limits
        if max(image.size) > self.settings.max_image_dimension:
            ratio = self.settings.max_image_dimension / max(image.size)
            new_size = tuple(int(dim * ratio) for dim in image.size)
            image = image.resize(new_size, Image.Resampling.LANCZOS)

        # Convert to PNG
        buffer = BytesIO()
        image.save(buffer, format='PNG', optimize=True)
        image_bytes = buffer.getvalue()

        return base64.b64encode(image_bytes).decode('utf-8')

    def validate_api_key(self) -> bool:
        """
        Validate that the API key works.

        Returns:
            True if the API key is valid
        """
        try:
            # Make a minimal API call to validate the key
            self.client.models.list()
            return True
        except Exception as e:
            logger.error(f"API key validation failed: {e}")
            return False

    def estimate_cost(self, image_count: int) -> Dict[str, float]:
        """
        Estimate the cost of processing images.

        Args:
            image_count: Number of images to process

        Returns:
            Dictionary with cost estimates
        """
        # Based on current OpenAI pricing (as of 2024)
        # These should be updated based on actual pricing
        cost_per_image = 0.01  # Approximate cost per image

        return {
            'estimated_cost': image_count * cost_per_image,
            'image_count': image_count,
            'cost_per_image': cost_per_image
        }