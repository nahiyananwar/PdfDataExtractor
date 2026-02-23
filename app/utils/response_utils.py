"""
Response Utilities - Standardized API response patterns

This module provides standardized response functions to ensure
consistent API responses across all endpoints.
"""
from typing import Any, Dict, Optional
from fastapi.responses import JSONResponse
from datetime import datetime


class APIResponse:
    """Standardized API response builder"""
    
    @staticmethod
    def success(
        data: Dict[str, Any] = None,
        message: str = "Operation completed successfully",
        metadata: Dict[str, Any] = None
    ) -> JSONResponse:
        """Create standardized success response."""
        response_data = {
            "success": True,
            "message": message,
            "data": data or {},
            "timestamp": datetime.utcnow().isoformat(),
            "error": None
        }
        
        if metadata:
            response_data["metadata"] = metadata
            
        return JSONResponse(
            status_code=200,
            content=response_data
        )
    
    @staticmethod
    def error(
        message: str,
        status_code: int = 400,
        error_code: str = None,
        details: Dict[str, Any] = None
    ) -> JSONResponse:
        """Create standardized error response."""
        response_data = {
            "success": False,
            "message": message,
            "data": {},
            "timestamp": datetime.utcnow().isoformat(),
            "error": {
                "code": error_code or f"HTTP_{status_code}",
                "message": message,
                "details": details or {}
            }
        }
        
        return JSONResponse(
            status_code=status_code,
            content=response_data
        )
    
    @staticmethod
    def extraction_success(
        formatted_data: Dict[str, Any],
        document_type: str,
        extraction_method: str,
        file_info: Dict[str, Any],
        processing_time_ms: int = 0,
        stage_timings: Dict[str, Any] = None,
        tokens_used: Dict[str, Any] = None,
        model: str = None,
        json_file: str = None,
        compliance_report: Dict[str, Any] = None,
    ) -> JSONResponse:
        """Create standardized extraction success response."""
        data = {
            "formatted_data": formatted_data,
            "document_type": document_type,
            "extraction_method": extraction_method,
            "processing_time_ms": processing_time_ms
        }
        
        if stage_timings:
            data["stage_timings"] = stage_timings
        
        if json_file:
            data["json_file"] = json_file

        if compliance_report:
            data["compliance_report"] = compliance_report
            
        metadata = {
            "file_info": file_info
        }
        
        if tokens_used:
            metadata["tokens_used"] = tokens_used
            
        if model:
            metadata["model"] = model
            
        return APIResponse.success(
            data=data,
            message="Extraction completed successfully",
            metadata=metadata
        )



# Convenience functions
def success_response(data=None, message="Success", metadata=None):
    """Shorthand for success response"""
    return APIResponse.success(data, message, metadata)


def error_response(message, status_code=400, error_code=None, details=None):
    """Shorthand for error response"""
    return APIResponse.error(message, status_code, error_code, details)


def validation_error(message="Invalid input provided"):
    """Shorthand for validation error response"""
    return APIResponse.error(
        message=message,
        status_code=422,
        error_code="VALIDATION_ERROR"
    )


def server_error(message="Internal server error occurred"):
    """Shorthand for server error response"""
    return APIResponse.error(
        message=message,
        status_code=500,
        error_code="SERVER_ERROR"
    )