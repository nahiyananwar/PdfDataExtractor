"""
Text Validation Middleware

Validates extracted text before sending to AI services.
Prevents prompt leakage when PDFs have no meaningful text content.
"""

from typing import Dict, Any, Tuple


# Minimum number of non-whitespace characters required for meaningful extraction
MIN_TEXT_LENGTH = 50

# Error messages
NO_TEXT_ERROR = "There is no text data in the pdf."


def validate_extracted_text(
    text: str,
    has_form_fields: bool = False
) -> Tuple[bool, str]:
    """
    Validate that extracted text has enough content for AI processing.
    
    Args:
        text: The extracted text from the PDF
        has_form_fields: Whether the PDF has form fields (bypass text check)
        
    Returns:
        Tuple of (is_valid, error_message).
        If valid, error_message is empty string.
    """
    # If there are form fields, text validation is not required
    if has_form_fields:
        return True, ""
    
    # Check if text is None or empty
    if not text:
        return False, NO_TEXT_ERROR
    
    # Check if text has enough meaningful (non-whitespace) content
    stripped_text = text.strip()
    if len(stripped_text) < MIN_TEXT_LENGTH:
        return False, NO_TEXT_ERROR
    
    return True, ""


def validate_document_text_for_ai(document_text: str) -> Dict[str, Any]:
    """
    Validate document text before sending to AI for extraction.
    Returns an error response dict if invalid, None if valid.
    
    Args:
        document_text: Text to validate before AI processing
        
    Returns:
        Error response dict if invalid, None if text is valid
    """
    is_valid, error_message = validate_extracted_text(document_text)
    
    if not is_valid:
        return {
            "success": False,
            "error": error_message
        }
    
    return None
