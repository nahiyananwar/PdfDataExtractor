"""
Extraction Controller

Handles HTTP request validation and response formatting.
Delegates business logic to extraction service.
"""

from fastapi import UploadFile, BackgroundTasks

from app.services.extraction.extraction_service import ExtractionService
from app.utils.response_utils import APIResponse, validation_error, server_error


class ExtractionController:
    """
    Controller for document extraction endpoints.
    
    Handles:
    - File validation
    - Service orchestration
    - Response formatting
    - Background task cleanup
    """
    
    def __init__(self):
        """Initialize controller with extraction service."""
        self.service = ExtractionService()
    
    async def extract_data(
        self, 
        file: UploadFile, 
        background_tasks: BackgroundTasks,
        on_progress=None
    ) -> dict:
        """
        Unified extraction endpoint handler.
        
        Args:
            file: Uploaded PDF file
            background_tasks: FastAPI background tasks for cleanup
            on_progress: Optional async callback for progress updates
            
        Returns:
            API response with extracted data
        """
        # Validate file presence
        if file is None:
            return validation_error("No file provided. Please upload a PDF file.")
        
        # Validate file type
        if not file.filename:
            return validation_error("Invalid file. Missing filename.")
        
        if not file.filename.lower().endswith('.pdf'):
            return validation_error("Invalid file type. Only PDF files are supported.")
        
        try:
            # Call service for extraction
            result = await self.service.extract_data(file, on_progress=on_progress)
            
            if not result.get("success"):
                return server_error(result.get("error", "Extraction failed"))
            
            # Schedule file cleanup
            if result.get("file_path"):
                from app.utils.utils import cleanup_temp_file
                background_tasks.add_task(cleanup_temp_file, result["file_path"])
            
            # Return success response
            return APIResponse.extraction_success(
                formatted_data=result.get("formatted_data", {}),
                file_info=result.get("file_info", {}),
                document_type=result.get("document_type", "Unknown"),
                extraction_method=result.get("extraction_method", "universal_ai"),
                processing_time_ms=result.get("processing_time_ms", 0),
                stage_timings=result.get("stage_timings", {}),
                tokens_used=result.get("tokens_used"),
                json_file=result.get("json_file"),
                compliance_report=result.get("compliance_report", {}),
            )
            
        except Exception as e:
            return server_error(f"Extraction failed: {str(e)}")
