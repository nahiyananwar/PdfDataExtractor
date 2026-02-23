"""
Extraction Service

Core business logic for document extraction.
Uses a universal AI-powered pipeline for all document types.
"""

import time
from pathlib import Path
from typing import Dict, Any

from fastapi import UploadFile

from app.utils.utils import save_upload_file, get_file_info, save_json_output
from app.modules.universal.universal_extractor import get_universal_extractor
from app.services.extraction.compliance_formatter import build_compliance_report
from app.config.config import Config


class ExtractionService:
    """
    Service for handling document extraction.
    Uses universal AI pipeline for all document types.
    """
    
    def __init__(self):
        """Initialize service components."""
        self.universal_extractor = get_universal_extractor()
    
    async def extract_data(
        self, 
        file: UploadFile,
        on_progress=None
    ) -> Dict[str, Any]:
        """
        Extract data from uploaded PDF file.
        
        Args:
            file: Uploaded PDF file
            on_progress: Optional async callback(stage, message) for progress updates
            
        Returns:
            Extraction result with formatted_data, compliance_report, processing_time_ms, etc.
        """
        start_time = time.perf_counter()
        
        # Save uploaded file
        save_result, file_path = await save_upload_file(file)
        
        if not save_result:
            return {
                "success": False,
                "error": file_path  # Contains error message in this case
            }
        
        file_path = Path(file_path)
        
        # Get file info
        file_info = get_file_info(file_path)
        
        try:
            # Use universal extraction pipeline
            result = await self.universal_extractor.extract_pdf(
                str(file_path),
                on_progress=on_progress
            )
            
            if not result.get("success"):
                return {
                    "success": False,
                    "error": result.get("error", "Extraction failed"),
                    "file_path": str(file_path)
                }
            
            elapsed_ms = round((time.perf_counter() - start_time) * 1000)
            
            # Build compliance report from AI data
            # _ai_data carries the full AI JSON (sections + compliance metadata).
            # Fallback to formatted_data when not present.
            ai_data = result.get("_ai_data", result.get("formatted_data", {}))
            compliance_report = build_compliance_report(
                extraction_result={
                    "success": True,
                    "extraction_method": result.get("extraction_method", "universal_ai"),
                    "processing_time_ms": elapsed_ms,
                    "stage_timings": result.get("stage_timings", {}),
                    "tokens_used": result.get("tokens_used"),
                    "page_count": result.get("page_count", 0),
                },
                file_info=file_info,
                ai_data=ai_data,
            )
            
            # Prepare extraction result
            extraction_result = {
                "success": True,
                "formatted_data": result.get("formatted_data", {}),
                "document_type": result.get("document_type", "Unknown"),
                "extraction_method": result.get("extraction_method", "universal_ai"),
                "processing_time_ms": elapsed_ms,
                "stage_timings": result.get("stage_timings", {}),
                "tokens_used": result.get("tokens_used"),
                "file_info": file_info,
                "file_path": str(file_path),
                "compliance_report": compliance_report,
            }
            
            # Save JSON output
            save_success, json_file = save_json_output(extraction_result)
            if save_success:
                extraction_result["json_file"] = json_file
            
            return extraction_result
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "file_path": str(file_path)
            }
