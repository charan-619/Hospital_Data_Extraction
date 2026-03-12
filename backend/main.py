"""
Medical Document OCR Backend — FastAPI

A generic, model-agnostic OCR backend that supports any OpenAI-compatible
vision model endpoint or Google Gemini's native API.

Pipeline modes:
  • single_phase  — Vision model extracts structured JSON directly
  • two_phase     — Vision model extracts text, then LLM structures it
  • mock          — Returns sample data for frontend testing
"""
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger(__name__)


import uuid
import time
import asyncio
import logging
import io
from datetime import datetime, timezone

from fastapi import FastAPI, File, UploadFile, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

from config import get_config
from services.ocr_pipeline import run_pipeline
from services.pdf_generator import generate_medical_pdf
from utils.helpers import save_output_to_file, save_uploaded_file


# ═══════════════════════════════════════════════════════════════════
# Constants
# ═══════════════════════════════════════════════════════════════════

ALLOWED_EXTENSIONS = {
    "image/jpeg", "image/png", "image/webp", "image/tiff",
    "image/jpg", "image/bmp", "application/pdf",
}
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB

# Silence the noisy "X changes detected" messages from watchfiles / uvicorn reloader
logging.getLogger("watchfiles").setLevel(logging.WARNING)
logging.getLogger("watchfiles.main").setLevel(logging.WARNING)

# ═══════════════════════════════════════════════════════════════════
# App
# ═══════════════════════════════════════════════════════════════════

app = FastAPI(
    title="Medical OCR API",
    description="Generic OCR backend — any OpenAI-compatible or Gemini vision model",
    version="3.0.0",
)

@app.on_event("startup")
async def configure_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        force=True,
    )

@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Application started — logging active")

    yield

    logger.info("Application shutting down")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount uploads directory for static file serving
import os
os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


# ═══════════════════════════════════════════════════════════════════
# Mock data
# ═══════════════════════════════════════════════════════════════════

MOCK_RESPONSE = {
    "text": (
        "OP Medical Record\n\n"
        "Patient Name: Mrs. B. RADHAMMA\n"
        "UHID: DDCH.20044\nPrescription No: OPCS124500\n"
        "Age/Sex: 63 Year(s) / Female\n"
        "Doctor Name: Dr. Sanjib K Sahu\n"
    ),
    "structured_data": {
        "patient_name": "Mrs. B. RADHAMMA",
        "uhid": "DDCH.20044",
        "prescription_no": "OPCS124500",
        "age_sex": "63 Year(s) / Female",
        "doctor_name": "Dr. Sanjib K Sahu",
        "facility_name": "DDH",
        "bill_date": "24-Feb-2026",
        "medications": [
            {"sr": 1, "drug_name": "VYMADA 50 MG", "route": "ORAL", "dose": "1 Tab",
             "frequency": "BD (TWICE DAILY)", "duration": "For 90 days", "remarks": "8AM-8PM AFTER FOOD"},
        ],
    },
    "confidence": 0.97,
    "pages": 1,
    "language": "en",
}


# ═══════════════════════════════════════════════════════════════════
# Routes
# ═══════════════════════════════════════════════════════════════════

@app.get("/api/health")
async def health_check():
    """Health check — returns current configuration."""
    cfg = get_config()
    return {
        "status": "healthy",
        "pipeline_mode": cfg.pipeline_mode,
        "mock_mode": cfg.mock_ocr,
        "ocr_provider": cfg.ocr.provider,
        "ocr_model": cfg.ocr.model_name or "(default)",
        "llm_provider": cfg.llm.provider,
        "llm_model": cfg.llm.model_name or "(default)",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/api/ocr")
async def extract_text(
    file: UploadFile = File(...),
    output_format: str = Query(
        default="markdown",
        pattern="^(text|markdown|json|html)$",
    ),
):
    """
    Accept a document upload and extract structured medical data.

    Pipeline mode is determined by ``PIPELINE_MODE`` in ``.env``.
    """
    request_id = str(uuid.uuid4())[:8]
    cfg = get_config()
    mode = cfg.pipeline_mode

    logger.info(
        "[%s] OCR request — file=%s, mode=%s, ocr=%s/%s",
        request_id, file.filename, mode,
        cfg.ocr.provider, cfg.ocr.model_name,
    )

    # ── Validate ──────────────────────────────────────────────────
    if file.content_type not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file.content_type}. "
                   f"Allowed: images (JPEG, PNG, WebP, TIFF, BMP) and PDFs.",
        )

    contents = await file.read()

    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Max {MAX_FILE_SIZE // (1024*1024)} MB.",
        )
    if not contents:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # Save file locally for UI display
    file_url = save_uploaded_file(contents, file.filename, request_id)

    # ── Mock mode ─────────────────────────────────────────────────
    if mode == "mock" or cfg.mock_ocr:
        return await _handle_mock(request_id, file.filename, file_url)

    # ── Run pipeline ──────────────────────────────────────────────
    start = time.time()

    try:
        result = await run_pipeline(contents, file.content_type, file.filename, cfg)
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except RuntimeError as e:
        logger.error("[%s] LLM call failed: %s", request_id, e)
        raise HTTPException(status_code=502, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.error("[%s] Unexpected error", request_id, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")

    # Save individual page images for the UI preview
    image_urls = []
    for i, (page_bytes, page_mime) in enumerate(result.get("pages", [])):
        ext = "png" if "png" in page_mime else "jpg"
        page_filename = f"page_{i+1}.{ext}"
        p_url = save_uploaded_file(page_bytes, page_filename, request_id)
        if p_url:
            image_urls.append(p_url)

    processing_time = round(time.time() - start, 2)
    logger.info("[%s] Pipeline complete in %ss", request_id, processing_time)

    response_data = {
        "id": request_id,
        "filename": file.filename,
        "file_url": file_url,
        "image_urls": image_urls,  # The frontend will use these for preview
        "text": result.get("extracted_text", ""),
        "markdown": result.get("extracted_text", ""),
        "structured_data": result.get("structured_data"),
        "confidence": None,
        "pages": len(image_urls),
        "language": "auto",
        "processing_time": processing_time,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    save_output_to_file(request_id, file.filename, response_data)
    return JSONResponse(content=response_data)


@app.post("/api/export-pdf")
async def export_pdf(data: dict):
    """Generate a medical record PDF from structured data."""
    try:
        pdf_bytes = generate_medical_pdf(data)
        
        # Log success and size for debugging
        logger.info("PDF generated successfully. Size: %d bytes", len(pdf_bytes))
        
        # Use StreamingResponse with BytesIO for robust binary delivery
        pdf_stream = io.BytesIO(pdf_bytes)
        filename = f"Medical_Record_{data.get('patient_name', 'Export')}.pdf"
        # Sanitize filename: remove quotes and non-ascii if necessary, but here we just wrap in quotes
        safe_filename = filename.replace('"', '').replace("'", "")
        
        return StreamingResponse(
            pdf_stream,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{safe_filename}"',
                "Access-Control-Expose-Headers": "Content-Disposition"
            }
        )
    except Exception as e:
        logger.error("PDF generation failed: %s", e, exc_info=True)
        # Return a meaningful error message
        return JSONResponse(
            status_code=500,
            content={"detail": f"PDF generation failed: {str(e)}"}
        )


async def _handle_mock(request_id: str, filename: str, file_url: str):
    """Return mock OCR response for testing."""
    logger.info("[%s] Mock mode — returning sample response", request_id)
    await asyncio.sleep(1.5)
    
    # In mock mode, if it's a PDF we'll pretend it has 1 page which is the file itself if it were an image,
    # or just use the file_url as the only page.
    image_urls = [file_url] 
    
    response_data = {
        "id": request_id,
        "filename": filename,
        "file_url": file_url,
        "image_urls": image_urls,
        "text": MOCK_RESPONSE["text"],
        "markdown": MOCK_RESPONSE["text"],
        "structured_data": MOCK_RESPONSE["structured_data"],
        "confidence": MOCK_RESPONSE["confidence"],
        "pages": MOCK_RESPONSE["pages"],
        "language": MOCK_RESPONSE["language"],
        "processing_time": 1.2,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    save_output_to_file(request_id, filename, response_data)
    return JSONResponse(content=response_data)

