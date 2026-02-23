# PDF Data Extractor

> An AI-powered, document-agnostic PDF data extraction platform. Upload any PDF — resume, invoice, contract, insurance form, certificate — and get back a clean, normalized, structured JSON in seconds.

---

## Table of Contents

1. [Overview](#overview)
2. [Features](#features)
3. [Architecture](#architecture)
4. [Project Structure](#project-structure)
5. [Tech Stack](#tech-stack)
6. [Installation & Setup](#installation--setup)
   - [Prerequisites](#prerequisites)
   - [Backend Setup](#backend-setup)
   - [Frontend Setup](#frontend-setup)
7. [Environment Variables](#environment-variables)
8. [Running the Application](#running-the-application)
9. [API Reference](#api-reference)
10. [Extraction Pipeline](#extraction-pipeline)
11. [AI Extraction Prompt](#ai-extraction-prompt)
12. [Output Format](#output-format)

---

## Overview

PDF Data Extractor is a full-stack application that extracts all meaningful information from any PDF document using a multi-stage pipeline:

1. **PyPDF** — direct, fast text extraction for digital PDFs
2. **Tesseract OCR** — image-based fallback for scanned documents
3. **Groq Llama 3.3 70B** — intelligent text normalization, classification, and structured output

The result is a clean, semantically-correct JSON object, regardless of the document type, PDF quality, or OCR artifacts. Broken words, letter-spaced names, corrupted emails, and split phone numbers are all repaired automatically.

---

## Features

### Backend
- 🗂️ **Universal extraction** — handles any document type (resumes, invoices, contracts, certificates, insurance forms, reports, etc.)
- 🧠 **AI-powered normalization** — repairs OCR artifacts, reconstructs broken emails/URLs/phones, enforces Title Case on all names
- 📄 **PyPDF + OCR parallel pipeline** — fast digital extraction with automatic scanned-PDF fallback
- 📡 **SSE streaming** — real-time progress events pushed to the client during extraction
- 📦 **Batch processing** — upload and process multiple PDFs sequentially via a single endpoint
- 🔍 **Document classification** — identifies document type with confidence score and category label
- 📋 **Compliance report** — structured summary with Classification, Key Extracted Information, and Page-Level Details cards
- 💾 **JSON output storage** — every extraction result is saved to the `output/` folder

### Frontend
- 🌙 **Light / Dark theme** — persistent preference stored in `localStorage`
- 🖱️ **Drag-and-drop file upload** — supports multi-file selection with size (50 MB) and type (PDF-only) validation
- 📊 **Live progress steps** — animated stage tracker: PDF Detection → Text Extraction → AI Processing → Structuring → Output Ready
- 📈 **Processing metrics** — timing breakdown per stage (PDF detection, text extraction, AI processing, structuring)
- 🗃️ **Per-file result tabs** — when processing a batch, switch between individual file results
- 📑 **Compliance report cards** — Classification Summary, Key Extracted Information, Page-Level Details

---

## Architecture

```
Request Flow:
  Browser → POST /api/extract-stream (SSE)
       ↓
  app/app.py                         ← FastAPI entry point
       ↓
  app/routes/index.py                ← Route aggregator
       ↓
  app/modules/extraction/routes.py   ← Endpoint definitions
       ↓
  app/modules/extraction/
    extraction_controller.py         ← File validation, response formatting
       ↓
  app/services/extraction/
    extraction_service.py            ← Business logic, pipeline orchestration
       ↓
  app/modules/universal/
    universal_extractor.py           ← PyPDF + OCR parallel extraction
       ↓
  app/services/ai/
    groq_service.py                  ← Groq Llama 3.3 70B API
       ↓
  app/services/extraction/
    compliance_formatter.py          ← Builds compliance report cards
```

---

## Project Structure

```
pdf_data_extractor/
│
├── app/                            # FastAPI backend
│   ├── app.py                      # Application entry point, CORS, router mounting
│   │
│   ├── config/
│   │   └── config.py               # Env-based configuration (Groq, paths, limits)
│   │
│   ├── constants/
│   │   ├── api_auth_header.json
│   │
│   ├── middleware/
│   │   └── text_validator.py       # Validates extracted text before AI processing
│   │
│   ├── modules/
│   │   ├── extraction/
│   │   │   ├── routes.py           # POST /api/extract-data, /extract-stream, /extract-batch-stream
│   │   │   └── extraction_controller.py  # Request validation, response building
│   │   └── universal/
│   │       └── universal_extractor.py    # Core parallel extraction engine
│   │
│   ├── routes/
│   │   └── index.py                # Central route aggregator
│   │
│   ├── services/
│   │   ├── ai/
│   │   │   └── groq_service.py     # Groq API client (Llama 3.3 70B)
│   │   ├── extraction/
│   │   │   ├── extraction_service.py    # Pipeline orchestration, result assembly
│   │   │   └── compliance_formatter.py  # Compliance report card builder
│   │   └── pypdf_extractor.py      # PyPDF text extraction utility
│   │
│   └── utils/
│       ├── utils.py                # File I/O: save, cleanup, get info, save JSON
│       └── response_utils.py       # Standardized API response builders (APIResponse)
│
├── frontend/                       # React + Vite frontend
│   └── src/
│       ├── main.jsx                # React root mount
│       ├── App.jsx                 # Root component: state, theme, file orchestration
│       ├── api.js                  # Fetch wrappers for all backend endpoints
│       ├── index.css               # Global design system (CSS variables, dark/light themes)
│       └── components/
│           ├── FileUpload.jsx      # Drag-and-drop, multi-file, size/type validation
│           ├── ProgressSteps.jsx   # Animated 5-stage extraction tracker
│           ├── ProcessingMetrics.jsx  # Stage timing breakdown display
│           ├── ComplianceReport.jsx   # Classification, extraction, page-detail cards
│           └── ResultDisplay.jsx   # Per-file result tabs and JSON viewer
│
├── uploads/                        # Temporary PDF storage (auto-created, auto-cleaned)
├── output/                         # Extraction JSON results (auto-created)
├── requirements.txt                # Python dependencies
├── Pipfile                         # Pipenv lockfile
└── .env                            # Environment variables (not committed)
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Backend framework** | FastAPI 0.100+ |
| **ASGI server** | Uvicorn |
| **AI model** | Groq — Llama 3.3 70B Versatile |
| **PDF text extraction** | PyPDF 3.15+ |
| **OCR** | Tesseract via `pytesseract` + `pdf2image` |
| **Image processing** | Pillow |
| **Streaming** | Server-Sent Events (SSE) via Starlette |
| **Frontend framework** | React 19 + Vite 7 |
| **Styling** | Vanilla CSS with CSS custom properties |

---

## Installation & Setup

### Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| Python | 3.10+ | |
| Node.js | 18+ | |
| Pipenv | latest | `pip install pipenv` |
| Tesseract OCR | 5.x | Optional — only needed for scanned PDFs |
| Poppler | latest | Optional — required by `pdf2image` for OCR |

#### Installing Tesseract (Windows)
Download the installer from [UB-Mannheim/tesseract](https://github.com/UB-Mannheim/tesseract/wiki) and add the install directory to your PATH, or set `TESSERACT_PATH` in `.env`.

#### Installing Poppler (Windows)
Download from [oschwartz10612/poppler-windows](https://github.com/oschwartz10612/poppler-windows/releases), extract it, and add the `bin/` folder to your PATH, or set `POPPLER_PATH` in `.env`.

---

### Backend Setup

```bash
# 1. Clone the repository
git clone <repo-url>
cd pdf_data_extractor

# 2. Install Python dependencies via Pipenv
pipenv install

# 3. Activate the virtual environment
pipenv shell

# 4. Copy the example env file and fill in your API key
cp .env.example .env
```

---

### Frontend Setup

```bash
cd frontend

# Install Node dependencies
npm install
```

---

## Environment Variables

Create a `.env` file in the project root (same level as `app/`):

```env
# ─── Groq Configuration (Required) ────────────────────────────────────────────
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
GROQ_TEMPERATURE=0
GROQ_MAX_TOKENS=4096

# ─── Application Settings ─────────────────────────────────────────────────────
DEBUG=False
SECRET_KEY=your-secret-key-change-in-production

# ─── PDF Processing ───────────────────────────────────────────────────────────
PDF_DPI=300
MAX_PAGES=50
MAX_CONTENT_LENGTH=52428800   # 50 MB

# ─── OCR (Optional) ───────────────────────────────────────────────────────────
# TESSERACT_PATH=C:/Program Files/Tesseract-OCR/tesseract.exe
# POPPLER_PATH=C:/path/to/poppler/bin
```

> **Get a Groq API key:** Sign up at [console.groq.com](https://console.groq.com) — the free tier supports Llama 3.3 70B.

---

## Running the Application

### Backend
```bash
# From the project root, with pipenv shell active:
uvicorn app.app:app --host 0.0.0.0 --port 8001 --reload
```
The API will be available at `http://localhost:8001`.  
Interactive docs: `http://localhost:8001/docs`

### Frontend
```bash
cd frontend
npm run dev
```
The UI will be available at `http://localhost:5173`.

---

## API Reference

### `POST /api/extract-data`
Standard JSON extraction (no streaming).

| Parameter | Type | Description |
|---|---|---|
| `file` | `multipart/form-data` | PDF file to extract |

**Response:**
```json
{
  "success": true,
  "message": "Extraction completed successfully",
  "data": {
    "formatted_data": { ... },
    "document_type": "Resume",
    "extraction_method": "universal_ai"
  },
  "metadata": {
    "file_info": { "name": "...", "size_bytes": 12345 },
    "tokens_used": { "prompt_tokens": 1200, "completion_tokens": 800 }
  },
  "timestamp": "2026-02-23T08:00:00.000Z",
  "error": null
}
```

---

### `POST /api/extract-stream`
SSE streaming extraction for a single PDF. Returns real-time progress events followed by the final result.

**SSE Event Types:**

| Event `type` | Payload fields | Description |
|---|---|---|
| `progress` | `stage`, `message`, `progress` (0–100) | Extraction stage update |
| `result` | `data` | Final extraction result (same shape as `/extract-data`) |
| `error` | `message` | Extraction failed |

---

### `POST /api/extract-batch-stream`
SSE streaming batch extraction. Accepts multiple PDFs (field name: `files`), processes them sequentially.

**SSE Event Types:**

| Event `type` | Payload fields | Description |
|---|---|---|
| `file_start` | `file_index`, `file_name`, `total_files` | A new file started processing |
| `progress` | `file_index`, `file_name`, `stage`, `message`, `progress` | Progress for the current file |
| `file_result` | `file_index`, `file_name`, `data` | File extraction complete |
| `file_error` | `file_index`, `file_name`, `message` | File extraction failed |
| `batch_done` | — | All files processed |

---

### `GET /health`
```json
{ "status": "healthy", "version": "1.0.0" }
```

---

## Extraction Pipeline

Each PDF goes through the following stages:

```
Stage 1 — PDF Detection
  • Reads PDF metadata (pages, file size, form fields)
  • Determines if the PDF is digital or scanned

Stage 2 — Text Extraction (Parallel)
  • PyPDF: attempts direct character extraction
  • If PyPDF yields ≥ 50 chars → used as primary text (fast path)
  • If PyPDF yields < 50 chars → falls back to OCR
    → pdf2image converts pages to images at configured DPI
    → Tesseract reads text from each image

Stage 3 — AI Processing
  • Cleaned text is sent to Groq Llama 3.3 70B
  • The model classifies the document, repairs OCR artifacts,
    and returns a normalized, structured JSON

Stage 4 — Result Structuring
  • AI JSON is parsed and validated
  • Compliance report cards are built
  • Result is saved to output/ as a timestamped JSON file

Stage 5 — Output Ready
  • Final structured response is returned (or streamed via SSE)
```

---

## AI Extraction Prompt

The AI is instructed to act as a **document intelligence system**, not just a text parser. Key behaviors:

- **Document classification** — identifies type (Resume, Invoice, Contract, etc.) with confidence score
- **Section naming** — creates semantic section names based on actual content, never generic labels
- **Text normalization:**
  - Collapses letter-by-letter spacing (`"J O H N  D O E"` → `"John Doe"`)
  - Reconstructs spaced emails (`"j o h n @ g m a i l . c o m"` → `"john@gmail.com"`)
  - Repairs broken URLs, removes inter-digit spaces in phone numbers
  - Forces Title Case on all person names
- **Header-as-data rule** — the first capitalized line of a resume/CV/letter is always extracted as the person's full name, not skipped as a label
- **No data loss** — every meaningful fact gets its own key-value pair; nothing is summarized or discarded

---

## Output Format

```json
{
  "document_type": "Resume",
  "classification_confidence": 0.97,
  "classification_explanation": "Document contains personal information, work history, education, and skills in a CV format.",
  "sections": {
    "Personal Information": {
      "full_name": "John Doe",
      "email": "johndoe@gmail.com",
      "phone": "+1 (555) 123-4567",
      "address": "123 Main Street, New York, NY 10001"
    },
    "Work Experience": [
      {
        "company": "Acme Corp",
        "title": "Senior Software Engineer",
        "start_date": "January 2020",
        "end_date": "Present"
      }
    ],
    "Education": [
      {
        "institution": "Massachusetts Institute of Technology",
        "degree": "B.Sc. Computer Science",
        "graduation_year": "2018"
      }
    ],
    "Skills": {
      "programming_languages": ["Python", "JavaScript", "TypeScript"],
      "frameworks": ["React", "FastAPI", "Django"]
    }
  },
  "section_icons": {
    "Personal Information": "👤",
    "Work Experience": "💼",
    "Education": "🎓",
    "Skills": "🛠️"
  },
  "page_details": [
    {
      "page": 1,
      "content_summary": "Personal information, objective statement, and work experience",
      "extraction_notes": "Clean digital text — PyPDF extraction used"
    }
  ]
}
```