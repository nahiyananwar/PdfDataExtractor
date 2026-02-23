"""
Compliance Report Formatter

Transforms raw extraction results into a card-based compliance review structure.
Keeps only: Classification Summary, Key Extracted Information, Page-Level Details.
"""

from typing import Any, Dict, List, Optional


def build_compliance_report(
    extraction_result: Dict[str, Any],
    file_info: Dict[str, Any],
    ai_data: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Build a structured compliance report from extraction results.

    Args:
        extraction_result: Full result dict from ExtractionService
        file_info: File metadata (name, size, path, etc.)
        ai_data: Parsed AI response dict containing sections + compliance metadata

    Returns:
        Dict with card keys for Classification, Extracted Info, and Page Details
    """
    sections = ai_data.get("sections", {}) if isinstance(ai_data, dict) else {}
    if not sections and isinstance(ai_data, dict):
        sections = {k: v for k, v in ai_data.items()
                    if k not in ("document_type", "classification_confidence",
                                 "classification_explanation", "field_confidence",
                                 "page_details", "validation_summary",
                                 "manual_review_reasons", "warnings", "success", "error")}

    document_type = (
        ai_data.get("document_type", None)
        if isinstance(ai_data, dict) else None
    ) or extraction_result.get("document_type", "Unknown")

    classification_confidence = (
        ai_data.get("classification_confidence", None)
        if isinstance(ai_data, dict) else None
    )

    classification_explanation = (
        ai_data.get("classification_explanation", None)
        if isinstance(ai_data, dict) else None
    )

    page_details: List[Dict] = (
        ai_data.get("page_details", [])
        if isinstance(ai_data, dict) else []
    )

    # ── Card: Document Classification Summary ─────────────────────────────────
    card_classification = {
        "title": "Document Classification Summary",
        "document_type": document_type,
        "classification_category": _classify_category(document_type),
        "confidence_score": classification_confidence,
        "confidence_label": _confidence_label(classification_confidence),
        "classification_explanation": classification_explanation or "Classification explanation not available.",
        "classification_status": _classification_status(classification_confidence),
    }

    # ── Card: Key Extracted Information ────────────────────────────────────────
    # Pass through the actual extracted sections as-is so the frontend can render them
    card_extracted = {
        "title": "Key Extracted Information",
        "sections": sections,
    }

    # ── Card: Page-Level Extraction Details ────────────────────────────────────
    if not page_details:
        page_count = extraction_result.get("page_count", 0)
        if page_count:
            page_details = [
                {
                    "page": i + 1,
                    "content_summary": "Page processed successfully",
                    "extraction_notes": "No page-specific issues noted",
                }
                for i in range(page_count)
            ]
        else:
            page_details = [
                {
                    "page": 1,
                    "content_summary": "Document processed as a single unit",
                    "extraction_notes": "Page-level breakdown not available for this extraction method",
                }
            ]

    card_pages = {
        "title": "Page-Level Extraction Details",
        "total_pages": len(page_details),
        "pages": page_details,
    }

    section_icons: Dict[str, str] = (
        ai_data.get("section_icons", {})
        if isinstance(ai_data, dict) else {}
    )

    return {
        "card_classification": card_classification,
        "card_extracted": card_extracted,
        "card_pages": card_pages,
        "section_icons": section_icons,
    }


# ── Helpers ───────────────────────────────────────────────────────────────────

def _confidence_label(confidence: Optional[float]) -> str:
    if confidence is None:
        return "Unknown"
    if confidence >= 0.85:
        return "High"
    if confidence >= 0.6:
        return "Medium"
    return "Low"


def _classify_category(document_type: str) -> str:
    """Map document type to a broad compliance category."""
    if not document_type or document_type == "Unknown":
        return "Unclassified"
    dt = document_type.lower()
    if any(k in dt for k in ("insurance", "acord", "policy", "certificate of")):
        return "Insurance & Risk"
    if any(k in dt for k in ("invoice", "receipt", "payment", "bill")):
        return "Financial"
    if any(k in dt for k in ("contract", "agreement", "terms")):
        return "Legal & Contractual"
    if any(k in dt for k in ("resume", "cv", "curriculum")):
        return "Human Resources"
    if any(k in dt for k in ("report", "analysis", "summary")):
        return "Reports & Analysis"
    if any(k in dt for k in ("form", "application", "registration")):
        return "Forms & Applications"
    if any(k in dt for k in ("certificate", "license", "permit")):
        return "Certifications & Licenses"
    return "General Document"


def _classification_status(confidence: Optional[float]) -> str:
    if confidence is None:
        return "UNVERIFIED"
    if confidence >= 0.7:
        return "CONFIRMED"
    return "UNCERTAIN"
