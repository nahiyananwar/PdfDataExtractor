"""
Groq API Service for Llama models.

Generic document extraction — no domain-specific logic.
"""
import json
from typing import Optional, Dict, Any
from groq import Groq
from app.config.config import Config


class GroqService:
    """Service for interacting with Groq API"""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Groq service

        Args:
            api_key: Groq API key (defaults to environment variable)
        """
        self.api_key = api_key or Config.GROQ_API_KEY
        self.model = Config.GROQ_MODEL
        self.temperature = Config.GROQ_TEMPERATURE
        self.max_tokens = Config.GROQ_MAX_TOKENS

        if not self.api_key:
            raise ValueError("GROQ_API_KEY is not configured")

        self.client = Groq(api_key=self.api_key)

    def chat_completion(
        self,
        messages: list,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        response_format: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Generate a chat completion using Groq

        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Override default temperature
            max_tokens: Override default max tokens
            response_format: Optional response format

        Returns:
            Response content and metadata
        """
        try:
            kwargs = {
                "model": self.model,
                "messages": messages,
                "temperature": temperature if temperature is not None else self.temperature,
                "max_tokens": max_tokens or self.max_tokens,
            }

            if response_format:
                kwargs["response_format"] = response_format

            response = self.client.chat.completions.create(**kwargs)

            return {
                "success": True,
                "content": response.choices[0].message.content,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                } if response.usage else {},
                "model": response.model
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "content": None
            }

    def test_connection(self) -> Dict[str, Any]:
        """Test connection to Groq API"""
        try:
            self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": "Say 'Connection successful'"}
                ],
                max_tokens=50,
                temperature=0
            )

            return {
                "success": True,
                "message": "Connected to Groq API",
                "model": self.model
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"Failed to connect: {str(e)}"
            }

    def extract_universal_data(self, document_text: str) -> Dict[str, Any]:
        """
        Extract structured data from any document using Groq.

        Args:
            document_text: Text extracted from PDF

        Returns:
            Dictionary with extracted data including compliance metadata
        """
        prompt = f"""You are an intelligent document extraction system.

The input text comes from PDFs and may contain broken words, random spaces inside words, letter-by-letter text, OCR artifacts, and line breaks in the middle of values.

Your task is NOT to preserve raw text.
Your task is to infer the INTENDED, HUMAN-READABLE data and return a clean, structured JSON result.

DOCUMENT TEXT:
{document_text}

----------------------------
CORE OBJECTIVES
----------------------------
1. Identify the document type.
2. Extract ALL meaningful information.
3. Normalize and repair corrupted text.
4. Organize data into logical sections.
5. Return clean, valid JSON only.

----------------------------
NORMALIZATION RULES (CRITICAL)
----------------------------
- Collapse spaces inside words.
- Reconstruct letter-spaced text into real words.
- Remove spaces inside emails, URLs, phone numbers, and IDs.
- Emails and URLs must NEVER contain spaces.
- Normalize phone numbers and dates to readable formats.
- Convert ALL person names to proper Title Case.
- A large standalone name at the top of the document IS the person's name and must be extracted.

Prefer semantic correctness over literal OCR output.

----------------------------
STRUCTURING RULES
----------------------------
- Create section names based on content (not generic names).
- Use objects for single entities and arrays for repeating entries.
- Each atomic fact must appear ONLY once.
- Do not summarize.
- Do not discard data.
- If data does not fit elsewhere, place it in "Other Information".

----------------------------
OUTPUT FORMAT (STRICT)
----------------------------
Return ONLY valid JSON in this exact structure:

{{{{
  "document_type": "",
  "classification_confidence": 0.0,
  "classification_explanation": "",
  "sections": {{{{
    "Section Name": {{{{
      "field_name": "cleaned_value"
    }}}},
    "Repeating Section": [
      {{{{
        "field_name": "cleaned_value"
      }}}}
    ]
  }}}},
  "section_icons": {{{{
    "Section Name": "🧠"
  }}}},
  "page_details": [
    {{{{
      "page": 1,
      "content_summary": "",
      "extraction_notes": ""
    }}}}
  ]
}}}}

----------------------------
ABSOLUTE RULES
----------------------------
- JSON only
- No markdown
- No explanations
- No duplicate data
- Be intelligent, not literal"""

        try:
            request_kwargs = {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": self.temperature,
                "max_tokens": self.max_tokens,
            }

            try:
                response = self.client.chat.completions.create(
                    **request_kwargs,
                    response_format={"type": "json_object"}
                )
            except Exception:
                response = self.client.chat.completions.create(**request_kwargs)

            response_text = response.choices[0].message.content
            extracted_data = self._parse_json_response(response_text)

            return {
                "success": True,
                "data": extracted_data,
                "raw_response": response_text,
                "model": self.model,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                } if response.usage else {}
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"Extraction failed: {str(e)}"
            }

    @staticmethod
    def _parse_json_response(response_text: str) -> Dict[str, Any]:
        """Parse JSON from response text, handling markdown code blocks"""
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            pass

        if "```json" in response_text:
            json_start = response_text.find("```json") + 7
            json_end = response_text.find("```", json_start)
            if json_end > json_start:
                try:
                    return json.loads(response_text[json_start:json_end].strip())
                except json.JSONDecodeError:
                    pass

        if "{" in response_text:
            json_start = response_text.find("{")
            json_end = response_text.rfind("}") + 1
            if json_end > json_start:
                try:
                    return json.loads(response_text[json_start:json_end])
                except json.JSONDecodeError:
                    pass

        return {"extracted_text": response_text}


# Singleton instance
_groq_service = None


def get_groq_service() -> GroqService:
    """Get or create Groq service singleton"""
    global _groq_service
    if _groq_service is None:
        _groq_service = GroqService()
    return _groq_service
