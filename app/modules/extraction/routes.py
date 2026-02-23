"""
Extraction Routes

API endpoints for document extraction:
- POST /api/extract-data          — Standard extraction (JSON response)
- POST /api/extract-stream        — SSE streaming with real-time progress (single PDF)
- POST /api/extract-batch-stream  — SSE streaming for multiple PDFs (sequential)
"""

import json
import asyncio
from fastapi import APIRouter, UploadFile, File, BackgroundTasks
from fastapi.responses import StreamingResponse
from typing import Optional, List

from app.modules.extraction.extraction_controller import ExtractionController


# Create router
router = APIRouter(prefix="/api", tags=["extraction"])

# Initialize controller
controller = ExtractionController()


@router.post("/extract-data")
async def extract_data(
    background_tasks: BackgroundTasks,
    file: Optional[UploadFile] = File(None),
    File_param: Optional[UploadFile] = File(None, alias="File")
):
    """Unified extraction endpoint for all document types (JSON response)."""
    uploaded_file = file if file is not None else File_param
    return await controller.extract_data(uploaded_file, background_tasks)


@router.post("/extract-stream")
async def extract_stream(
    background_tasks: BackgroundTasks,
    file: Optional[UploadFile] = File(None),
    File_param: Optional[UploadFile] = File(None, alias="File")
):
    """
    SSE streaming extraction endpoint for a single PDF.

    Sends real-time progress events during extraction.
    Final event contains the full extraction result.
    """
    uploaded_file = file if file is not None else File_param

    if uploaded_file is None:
        async def error_stream():
            yield f"data: {json.dumps({'type': 'error', 'message': 'No file provided'})}\n\n"
        return StreamingResponse(error_stream(), media_type="text/event-stream")

    if not uploaded_file.filename or not uploaded_file.filename.lower().endswith('.pdf'):
        async def error_stream():
            yield f"data: {json.dumps({'type': 'error', 'message': 'Invalid file type. Only PDF files are supported.'})}\n\n"
        return StreamingResponse(error_stream(), media_type="text/event-stream")

    progress_queue: asyncio.Queue = asyncio.Queue()

    async def on_progress(stage: str, message: str, progress: int):
        await progress_queue.put({
            "type": "progress",
            "stage": stage,
            "message": message,
            "progress": progress
        })

    async def run_extraction():
        try:
            result = await controller.extract_data(
                uploaded_file, background_tasks, on_progress=on_progress
            )
            if hasattr(result, 'body'):
                result_data = json.loads(result.body.decode())
            else:
                result_data = result
            await progress_queue.put({"type": "result", "data": result_data})
        except Exception as e:
            await progress_queue.put({"type": "error", "message": str(e)})

    async def event_generator():
        task = asyncio.create_task(run_extraction())
        while True:
            event = await progress_queue.get()
            yield f"data: {json.dumps(event)}\n\n"
            if event["type"] in ("result", "error"):
                break
        await task

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.post("/extract-batch-stream")
async def extract_batch_stream(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...)
):
    """
    SSE streaming batch extraction for multiple PDFs.

    Processes files sequentially. Each SSE event includes:
      - file_index  : 0-based index of the file being processed
      - file_name   : original filename
      - type        : 'file_start' | 'progress' | 'file_result' | 'file_error' | 'batch_done'
    """
    if not files:
        async def error_stream():
            yield f"data: {json.dumps({'type': 'error', 'message': 'No files provided'})}\n\n"
        return StreamingResponse(error_stream(), media_type="text/event-stream")

    valid_files = [f for f in files if f.filename and f.filename.lower().endswith('.pdf')]
    if not valid_files:
        async def error_stream():
            yield f"data: {json.dumps({'type': 'error', 'message': 'No valid PDF files found'})}\n\n"
        return StreamingResponse(error_stream(), media_type="text/event-stream")

    progress_queue: asyncio.Queue = asyncio.Queue()

    async def process_all():
        for idx, uploaded_file in enumerate(valid_files):
            file_name = uploaded_file.filename

            await progress_queue.put({
                "type": "file_start",
                "file_index": idx,
                "file_name": file_name,
                "total_files": len(valid_files)
            })

            async def on_progress(stage: str, message: str, progress: int,
                                   _idx=idx, _name=file_name):
                await progress_queue.put({
                    "type": "progress",
                    "file_index": _idx,
                    "file_name": _name,
                    "stage": stage,
                    "message": message,
                    "progress": progress
                })

            try:
                result = await controller.extract_data(
                    uploaded_file, background_tasks, on_progress=on_progress
                )
                if hasattr(result, 'body'):
                    result_data = json.loads(result.body.decode())
                else:
                    result_data = result

                await progress_queue.put({
                    "type": "file_result",
                    "file_index": idx,
                    "file_name": file_name,
                    "data": result_data
                })

            except Exception as e:
                await progress_queue.put({
                    "type": "file_error",
                    "file_index": idx,
                    "file_name": file_name,
                    "message": str(e)
                })

        await progress_queue.put({"type": "batch_done"})

    async def event_generator():
        task = asyncio.create_task(process_all())
        while True:
            event = await progress_queue.get()
            yield f"data: {json.dumps(event)}\n\n"
            if event["type"] == "batch_done":
                break
        await task

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )