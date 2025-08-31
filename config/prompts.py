
"""
AI prompt templates and management.
"""

from typing import Dict, Optional


class PromptManager:
    """Manages prompts for different document types and contexts."""

    # Base extraction prompt
    BASE_EXTRACTION_PROMPT = """You are a document to Markdown converter. 
Convert the provided image to clean, well-structured Markdown.

Key Requirements:
1. Extract ALL visible text accurately
2. Preserve document structure and hierarchy
3. Format headings appropriately (# for main title, ## for sections, etc.)
4. Convert bullet points to proper Markdown lists
5. Preserve tables using Markdown table syntax
6. Maintain paragraph breaks and spacing
7. Include any visible links or references
8. For diagrams or images, provide brief descriptions in italics

Output only clean Markdown without any explanations or metadata."""

    # Specialized prompts for different contexts
    PROMPTS = {
        "powerpoint": """You are converting a PowerPoint slide to Markdown.

Special Instructions:
- Each slide should have ONE main # heading
- Use ### for subheadings (not ##)
- Preserve bullet point hierarchies with proper indentation
- Convert any speaker notes if visible
- Describe diagrams, charts, or images briefly in italics
- Maintain slide layout structure

Extract all text and convert to clean Markdown.""",

        "pdf": """You are converting a PDF page to Markdown.

Special Instructions:
- Maintain document hierarchy with appropriate heading levels
- Preserve formatting like bold, italic, and code blocks
- Convert footnotes and references appropriately
- Handle multi-column layouts by merging logically
- Preserve table structures
- Include page numbers if visible

Extract all text and convert to clean Markdown.""",

        "technical": """You are converting a technical document to Markdown.

Special Instructions:
- Preserve code blocks with appropriate language tags
- Maintain mathematical formulas using LaTeX syntax
- Convert technical diagrams descriptions accurately
- Preserve command-line examples
- Keep technical terminology exact
- Format API references and parameters clearly

Extract all technical content accurately."""
    }

    def get_extraction_prompt(self, context: str = "default") -> str:
        """
        Get the appropriate extraction prompt for the context.

        Args:
            context: Type of document or context

        Returns:
            Appropriate prompt string
        """
        # Check for specialized prompt
        for key in self.PROMPTS:
            if key in context.lower():
                return self.PROMPTS[key]

        # Return base prompt as default
        return self.BASE_EXTRACTION_PROMPT

    def get_custom_prompt(self, template: str, **kwargs) -> str:
        """
        Generate a custom prompt from a template.

        Args:
            template: Prompt template with placeholders
            **kwargs: Values to fill placeholders

        Returns:
            Formatted prompt string
        """
        return template.format(**kwargs)