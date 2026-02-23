"""
Universal PDF Extractor

Extracts data from any PDF using parallel PyPDF + OCR processing.
Uses Groq models for intelligent data organization.
"""
import asyncio
import logging
import time
from pathlib import Path
from typing import Optional, Dict, Any, List, Callable
from concurrent.futures import ThreadPoolExecutor

# PDF processing
from pypdf import PdfReader

# Try to import OCR dependencies (optional)
try:
    from pdf2image import convert_from_path
    from PIL import Image
    PDF2IMAGE_AVAILABLE = True
except ImportError:
    PDF2IMAGE_AVAILABLE = False

try:
    import pytesseract
    PYTESSERACT_AVAILABLE = True
except ImportError:
    PYTESSERACT_AVAILABLE = False

from app.config.config import Config
from app.services.ai.groq_service import get_groq_service

# Suppress PyPDF internal warnings (but keep our own logger)
logging.getLogger("pypdf").setLevel(logging.ERROR)

# ── Module-level logger ────────────────────────────────────────────────────────
logger = logging.getLogger("extractor")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(
        "\033[36m[EXTRACTOR]\033[0m %(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%H:%M:%S"
    ))
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)
    logger.propagate = False


def _sep(char="─", width=60):
    return char * width


class UniversalPDFExtractor:
    """
    Universal PDF extractor with parallel processing.

    Uses PyPDF for direct text extraction, with OCR fallback for
    scanned documents. Both run in parallel for speed.
    """

    def __init__(self, config=None):
        """Initialize the PDF extractor"""
        self.config = config or Config
        self.groq_service = None  # Lazy initialization

        # Log library status once at init
        logger.info(_sep())
        logger.info("UniversalPDFExtractor initialized")
        logger.info(f"  pypdf        : ✓ available (always)")
        logger.info(f"  pdf2image    : {'✓ available' if PDF2IMAGE_AVAILABLE else '✗ NOT available — OCR image conversion disabled'}")
        logger.info(f"  pytesseract  : {'✓ available' if PYTESSERACT_AVAILABLE else '✗ NOT available — OCR text extraction disabled'}")
        logger.info(f"  OCR enabled  : {PDF2IMAGE_AVAILABLE and PYTESSERACT_AVAILABLE}")
        logger.info(f"  Model        : {self.config.GROQ_MODEL}")
        logger.info(f"  Max tokens   : {self.config.GROQ_MAX_TOKENS}")
        logger.info(_sep())

    async def extract_pdf(
        self,
        pdf_path: str,
        dpi: Optional[int] = None,
        on_progress: Optional[Callable] = None
    ) -> Dict[str, Any]:
        """
        Extract data from any PDF file using parallel processing.
        """
        dpi = dpi or self.config.PDF_DPI
        stage_timings = {}
        filename = Path(pdf_path).name

        async def report(stage: str, message: str, progress: int):
            if on_progress:
                await on_progress(stage, message, progress)

        logger.info(_sep("═"))
        logger.info(f"START extraction  →  {filename}")
        logger.info(_sep("═"))

        try:
            # Initialize Groq service on first use
            if self.groq_service is None:
                logger.info("Initializing Groq service (first request)...")
                self.groq_service = get_groq_service()
                logger.info(f"Groq service ready. Model: {self.groq_service.model}")

            # ── Stage 1: PDF Detection ─────────────────────────────────────────
            t0 = time.perf_counter()
            await report("pdf_detection", "Analyzing PDF structure...", 10)
            logger.info(_sep())
            logger.info("STAGE 1  │  PDF Detection")
            logger.info(_sep())

            if not Path(pdf_path).exists():
                logger.error(f"  File not found: {pdf_path}")
                return {"success": False, "error": "PDF file not found"}

            file_size_kb = round(Path(pdf_path).stat().st_size / 1024, 1)
            logger.info(f"  File          : {filename}")
            logger.info(f"  Size          : {file_size_kb} KB")

            page_count = 0
            is_fillable = False
            field_count = 0
            try:
                reader = PdfReader(pdf_path)
                page_count = len(reader.pages)
                fields = reader.get_fields()
                is_fillable = fields is not None and len(fields) > 0
                field_count = len(fields) if fields else 0
            except Exception as e:
                logger.warning(f"  PdfReader init warning: {e}")

            logger.info(f"  Pages         : {page_count}")
            logger.info(f"  Fillable form : {is_fillable} ({field_count} fields detected)")
            logger.info(f"  DPI for OCR   : {dpi}")

            stage_timings["pdf_detection_ms"] = round((time.perf_counter() - t0) * 1000)
            logger.info(f"  ✓ Detection done in {stage_timings['pdf_detection_ms']}ms")

            # ── Stage 2: Text Extraction ───────────────────────────────────────
            t1 = time.perf_counter()
            await report("text_extraction", "Extracting text content...", 30)
            logger.info(_sep())
            logger.info("STAGE 2  │  Text Extraction")
            logger.info(_sep())

            # Form fields (synchronous, fast)
            if is_fillable:
                logger.info("  Extracting form fields (fillable PDF)...")
                form_fields = self._extract_form_fields(pdf_path)
                tf_count = len(form_fields.get("text_fields", {}))
                cb_count = len(form_fields.get("checkboxes", {}))
                logger.info(f"  Form fields   : {tf_count} text fields, {cb_count} checkboxes")
            else:
                form_fields = {}
                logger.info("  No fillable form fields (not a fillable PDF)")

            loop = asyncio.get_event_loop()

            # Launch PyPDF and OCR in parallel
            logger.info("  Launching PyPDF and OCR tasks in parallel...")

            def run_pypdf():
                logger.debug("  [pypdf thread] Starting _extract_text_directly()...")
                result = self._extract_text_directly(pdf_path)
                char_count = len(result.strip()) if result else 0
                logger.debug(f"  [pypdf thread] Done — extracted {char_count} chars")
                return result

            def run_ocr():
                if not PDF2IMAGE_AVAILABLE:
                    logger.warning("  [ocr thread] SKIPPED — pdf2image not installed")
                    return "", 0
                if not PYTESSERACT_AVAILABLE:
                    logger.warning("  [ocr thread] SKIPPED — pytesseract not installed")
                    return "", 0
                logger.debug(f"  [ocr thread] Converting PDF to images at {dpi} DPI...")
                images = self._convert_pdf_to_images(pdf_path, dpi)
                if not images:
                    logger.warning("  [ocr thread] No images produced — convert_from_path returned empty list")
                    return "", 0
                logger.debug(f"  [ocr thread] {len(images)} page image(s) produced, running Tesseract...")
                ocr_text = self._extract_text_from_images(images)
                char_count = len(ocr_text.strip()) if ocr_text else 0
                logger.debug(f"  [ocr thread] Done — OCR extracted {char_count} chars")
                return ocr_text, len(images)

            pypdf_task = loop.run_in_executor(None, run_pypdf)
            ocr_task   = loop.run_in_executor(None, run_ocr)

            # Wait for PyPDF first (fast)
            direct_text = await pypdf_task
            pypdf_chars = len(direct_text.strip()) if direct_text else 0
            logger.info(f"  PyPDF result  : {pypdf_chars} chars extracted")

            ocr_text = ""
            full_text = ""
            extraction_method = "pypdf"

            PYPDF_MIN_CHARS = 50  # threshold to consider pypdf successful

            if direct_text and len(direct_text.strip()) > PYPDF_MIN_CHARS:
                full_text = direct_text
                extraction_method = "pypdf"
                logger.info(f"  ✓ Using PyPDF text ({pypdf_chars} chars ≥ threshold of {PYPDF_MIN_CHARS})")
                logger.info("  OCR task still running but result will be discarded (pypdf succeeded)")
                # Cancel OCR to avoid waste? We can't cancel futures, but we just ignore the result.
            else:
                logger.warning(
                    f"  ✗ PyPDF text insufficient ({pypdf_chars} chars < threshold of {PYPDF_MIN_CHARS})"
                )
                if pypdf_chars == 0:
                    logger.warning("    Reason: PyPDF extracted 0 chars — likely a scanned/image-only PDF")
                else:
                    logger.warning(f"    Reason: Text found ({pypdf_chars} chars) but below minimum threshold ({PYPDF_MIN_CHARS})")
                    logger.warning("    This may indicate a scanned PDF with partial embedded text")

                logger.info("  → Falling back to OCR, waiting for OCR task to complete...")
                ocr_result = await ocr_task
                if isinstance(ocr_result, tuple):
                    ocr_text, ocr_pages = ocr_result
                else:
                    ocr_text = ocr_result
                    ocr_pages = 0

                ocr_chars = len(ocr_text.strip()) if ocr_text else 0
                logger.info(f"  OCR result    : {ocr_chars} chars from {ocr_pages} page(s)")

                if ocr_text and ocr_chars > 0:
                    full_text = ocr_text
                    extraction_method = "ocr"
                    logger.info(f"  ✓ Using OCR text ({ocr_chars} chars)")
                else:
                    extraction_method = "form_fields_only"
                    logger.warning("  ✗ OCR also returned no text")
                    if not PDF2IMAGE_AVAILABLE:
                        logger.warning("    Root cause: pdf2image is NOT installed — cannot render PDF to images")
                    elif not PYTESSERACT_AVAILABLE:
                        logger.warning("    Root cause: pytesseract is NOT installed — cannot run OCR")
                    else:
                        logger.warning("    Root cause: Tesseract found no readable text in the rendered images")
                    logger.info(f"  → Falling back to form_fields_only (fields available: {bool(form_fields)})")

            full_text_chars = len(full_text.strip()) if full_text else 0
            logger.info(_sep("-"))
            logger.info(f"  EXTRACTION METHOD : {extraction_method.upper()}")
            logger.info(f"  Total text chars  : {full_text_chars}")
            logger.info(f"  Form fields used  : {bool(form_fields)}")
            logger.info(_sep("-"))

            stage_timings["text_extraction_ms"] = round((time.perf_counter() - t1) * 1000)
            logger.info(f"  ✓ Text extraction done in {stage_timings['text_extraction_ms']}ms")

            if not full_text and not form_fields:
                logger.error("  No usable content at all — returning failure")
                return {
                    "success": False,
                    "error": "No text could be extracted. Document may be image-only without readable text."
                }

            # ── Stage 3: AI Processing ─────────────────────────────────────────
            t2 = time.perf_counter()
            await report("ai_processing", "AI analyzing document content...", 55)
            await asyncio.sleep(0.05)

            logger.info(_sep())
            logger.info("STAGE 3  │  AI Processing")
            logger.info(_sep())

            # Build context for AI
            ai_context = ""

            if full_text and full_text.strip():
                ai_context += "=== DOCUMENT TEXT ===\n"
                ai_context += full_text + "\n\n"
                logger.info(f"  Added document text  : {len(full_text.strip())} chars")

            if form_fields and form_fields.get('text_fields'):
                ai_context += "=== FORM FIELD VALUES ===\n"
                for field_name, field_value in form_fields.get('text_fields', {}).items():
                    clean_name = field_name.replace('[', '').replace(']', '').replace('.', ' ')
                    ai_context += f"{clean_name}: {field_value}\n"
                ai_context += "\n"
                logger.info(f"  Added form fields    : {len(form_fields.get('text_fields', {}))} text fields")

            if form_fields and form_fields.get('checkboxes'):
                ai_context += "=== CHECKBOX VALUES ===\n"
                for cb_name, cb_value in form_fields.get('checkboxes', {}).items():
                    clean_name = cb_name.replace('[', '').replace(']', '').replace('.', ' ')
                    status = "CHECKED" if cb_value else "UNCHECKED"
                    ai_context += f"{clean_name}: {status}\n"
                ai_context += "\n"
                logger.info(f"  Added checkboxes     : {len(form_fields.get('checkboxes', {}))} fields")

            total_ctx_chars = len(ai_context)
            logger.info(f"  Total AI context     : {total_ctx_chars} chars (~{total_ctx_chars // 4} tokens estimated)")
            logger.info(f"  Sending to Groq model: {self.config.GROQ_MODEL}")

            ai_result = await loop.run_in_executor(
                None,
                lambda: self.groq_service.extract_universal_data(ai_context)
            )

            stage_timings["ai_processing_ms"] = round((time.perf_counter() - t2) * 1000)

            if ai_result.get("success"):
                usage = ai_result.get("usage", {})
                logger.info(f"  ✓ AI response received in {stage_timings['ai_processing_ms']}ms")
                logger.info(f"  Tokens used          : prompt={usage.get('prompt_tokens','?')} | completion={usage.get('completion_tokens','?')} | total={usage.get('total_tokens','?')}")
                logger.info(f"  Model reported       : {ai_result.get('model', '?')}")
            else:
                logger.error(f"  ✗ AI call failed: {ai_result.get('error', 'unknown error')}")

            # ── Stage 4: Result Structuring ────────────────────────────────────
            t3 = time.perf_counter()
            await report("structuring", "Formatting extraction results...", 85)
            await asyncio.sleep(0)

            logger.info(_sep())
            logger.info("STAGE 4  │  Result Structuring")
            logger.info(_sep())

            if not ai_result.get("success"):
                logger.warning("  AI failed — falling back to raw form fields if available")
                if form_fields:
                    logger.info("  ✓ Returning form fields as fallback result")
                    return {
                        "success": True,
                        "formatted_data": form_fields,
                        "document_type": "Unknown",
                        "extraction_method": "form_fields_only",
                        "stage_timings": stage_timings
                    }
                return ai_result

            ai_data = ai_result.get("data", {})

            if isinstance(ai_data, dict):
                extracted_data = ai_data.get("sections", {})
                document_type = ai_data.get("document_type", "Unknown")

                if not extracted_data and ai_data:
                    extracted_data = {k: v for k, v in ai_data.items()
                                    if k not in ["document_type", "success", "error",
                                                 "classification_confidence",
                                                 "classification_explanation",
                                                 "section_icons", "page_details"]}
                    logger.info("  No 'sections' key found — using top-level AI data keys")
            else:
                extracted_data = ai_data if ai_data else {}
                document_type = "Unknown"

            section_names = list(extracted_data.keys()) if isinstance(extracted_data, dict) else []
            logger.info(f"  Document type  : {document_type}")
            logger.info(f"  Sections found : {len(section_names)}")
            for i, name in enumerate(section_names, 1):
                logger.info(f"    {i:2d}. {name}")

            stage_timings["structuring_ms"] = round((time.perf_counter() - t3) * 1000)
            logger.info(f"  ✓ Structuring done in {stage_timings['structuring_ms']}ms")

            # ── Stage 5: Output Ready ──────────────────────────────────────────
            await report("output_ready", "Extraction complete!", 100)
            await asyncio.sleep(0)

            total_ms = sum(stage_timings.values())
            logger.info(_sep("═"))
            logger.info(f"COMPLETE  │  {filename}")
            logger.info(f"  Method         : {extraction_method}")
            logger.info(f"  Document type  : {document_type}")
            logger.info(f"  Sections       : {len(section_names)}")
            logger.info(f"  Timing breakdown:")
            for stage, ms in stage_timings.items():
                label = stage.replace("_ms", "").replace("_", " ").title()
                logger.info(f"    {label:<22}: {ms}ms")
            logger.info(f"  Total wall time: {total_ms}ms")
            logger.info(_sep("═"))

            return {
                "success": True,
                "formatted_data": extracted_data,
                "document_type": document_type,
                "tokens_used": ai_result.get("usage", {}),
                "model": self.config.GROQ_MODEL,
                "extraction_method": f"universal_ai ({extraction_method})",
                "page_count": page_count,
                "stage_timings": stage_timings,
                "_ai_data": ai_data,
            }

        except Exception as e:
            logger.exception(f"FATAL extraction error for {filename}: {e}")
            return {
                "success": False,
                "error": f"PDF extraction failed: {str(e)}"
            }

    def _extract_text_directly(self, pdf_path: str) -> str:
        """Extract text directly from PDF using PyPDF"""
        try:
            all_text = []
            with open(pdf_path, 'rb') as pdf_file:
                pdf_reader = PdfReader(pdf_file)
                num_pages = min(len(pdf_reader.pages), self.config.MAX_PAGES)
                logger.debug(f"  [pypdf] Reading {num_pages} page(s)...")

                for i in range(num_pages):
                    try:
                        page = pdf_reader.pages[i]
                        text = page.extract_text()
                        if text and text.strip():
                            all_text.append(f"--- PAGE {i + 1} ---\n{text}\n")
                            logger.debug(f"  [pypdf] Page {i+1}: {len(text.strip())} chars")
                        else:
                            logger.debug(f"  [pypdf] Page {i+1}: no text")
                    except Exception as page_err:
                        logger.debug(f"  [pypdf] Page {i+1}: error — {page_err}")
                        continue

            return "\n".join(all_text)

        except Exception as e:
            logger.error(f"  [pypdf] _extract_text_directly failed: {e}")
            return ""

    def _convert_pdf_to_images(self, pdf_path: str, dpi: int) -> List:
        """Convert PDF pages to images for OCR"""
        if not PDF2IMAGE_AVAILABLE:
            return []

        try:
            max_pages = self.config.MAX_PAGES
            images = convert_from_path(
                pdf_path,
                dpi=dpi,
                first_page=1,
                last_page=max_pages
            )
            return images
        except Exception as e:
            logger.error(f"  [ocr] convert_from_path failed: {e}")
            return []

    def _extract_text_from_images(self, images: List) -> str:
        """Extract text from images using OCR"""
        if not PYTESSERACT_AVAILABLE:
            return ""

        try:
            all_text = []
            for i, image in enumerate(images, 1):
                try:
                    text = pytesseract.image_to_string(image)
                    if text.strip():
                        all_text.append(f"--- PAGE {i} ---\n{text}\n")
                except Exception as page_err:
                    logger.debug(f"  [ocr] Page {i} Tesseract error: {page_err}")
                    continue

            return "\n".join(all_text)

        except Exception as e:
            logger.error(f"  [ocr] _extract_text_from_images failed: {e}")
            return ""

    def _extract_form_fields(self, pdf_path: str) -> Dict[str, Any]:
        """Extract form fields directly from PDF"""
        try:
            with open(pdf_path, 'rb') as pdf_file:
                pdf_reader = PdfReader(pdf_file)

                if not pdf_reader.get_fields():
                    return {}

                text_fields = {}
                checkboxes = {}
                radio_buttons = {}
                dropdowns = {}

                for field_name, field in pdf_reader.get_fields().items():
                    field_type = field.get("/FT")
                    field_value = field.get("/V")

                    if field_type == "/Tx":
                        text_fields[field_name] = field_value or ""
                    elif field_type == "/Ch":
                        dropdowns[field_name] = field_value or ""
                    elif field_type == "/Btn":
                        flags = field.get("/Ff", 0)
                        if flags & 0x8000:
                            radio_buttons[field_name] = field_value or ""
                        else:
                            checkboxes[field_name] = bool(field_value and field_value != "Off")

                return {
                    "text_fields": text_fields,
                    "checkboxes": checkboxes,
                    "radio_buttons": radio_buttons,
                    "dropdowns": dropdowns
                }

        except Exception as e:
            logger.error(f"  [form fields] _extract_form_fields failed: {e}")
            return {}


# Singleton instance
_universal_extractor = None


def get_universal_extractor() -> UniversalPDFExtractor:
    """Get or create universal extractor singleton"""
    global _universal_extractor
    if _universal_extractor is None:
        _universal_extractor = UniversalPDFExtractor()
    return _universal_extractor
