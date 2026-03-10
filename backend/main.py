"""
Chandra OCR Backend — FastAPI Proxy Server
Supports multiple OCR engines:
  1. Chandra OCR via Kaggle (ngrok endpoint)
  2. Google Gemini Vision API
  3. Mock mode for testing
"""

import os
import io
import time
import re
import json
import uuid
import base64
import logging
import fitz  # PyMuPDF
from pathlib import Path
from datetime import datetime, timezone
from prompts.prompts import GEMINI_EXTRACTION_PROMPT, CHANDRA_OCR_PROMPT, CHANDRA_MARKDOWN_PROMPT

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, File, UploadFile, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from structurer import structure_with_gemini

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
_env_path = Path(__file__).resolve().parent.parent / ".env"

ALLOWED_EXTENSIONS = {
    "image/jpeg", "image/png", "image/webp", "image/tiff",
    "image/jpg", "image/bmp",
    "application/pdf",
}
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("chandra-ocr-backend")

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Chandra OCR API",
    description="Proxy server for Chandra OCR (Kaggle) and Gemini Vision OCR",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _get_config():
    """Re-read .env on every call so changes take effect without restart."""
    load_dotenv(_env_path, override=True)
    return {
        "ocr_engine": os.getenv("OCR_ENGINE", "mock").lower(),
        "kaggle_url": os.getenv("KAGGLE_OCR_URL", "").rstrip("/"),
        "mock_ocr": os.getenv("MOCK_OCR", "false").lower() == "true",
        "gemini_api_key": os.getenv("GEMINI_API_KEY", ""),
    }


# ---------------------------------------------------------------------------
# Mock data
# ---------------------------------------------------------------------------
MOCK_RESPONSE = {
    "text": (
        "OP Medical Record\n\n"
        "Patient Name: Mrs. B. RADHAMMA\n"
        "UHID: DDCH.20044\n"
        "Prescription No: OPCS124500\n"
        "Age/Sex: 63 Year(s) / Female\n"
        "Doctor Name: Dr. Sanjib K Sahu\n"
        "Referred By: Sanjib K Sahu\n"
        "Facility Name: DDH\n"
        "Bill Date: 24-Feb-2026\n"
        "Address: HYDERABAD Hyderabad HYDERABAD Telangana 500036\n\n"
        "Vitals:\n"
        "Systolic BP: 110/80 | SPO2: 97 | Pulse Rate: 104 | Weight: 64.0\n\n"
        "Physical Examination: NOTHING SIGNIFICANT\n\n"
        "Lifestyle Advise:\n"
        "1. CONTINUE TAKE MEDICATION\n"
        "2. Next Visit After 3 Months\n\n"
        "Next Visit Date: 26 May 2026\n\n"
        "Recent Investigation & Medication: ECHO-FAIR LV FUNCTION\n\n"
        "Medication:\n"
        "| Sr. | Drug Name | Route | Dose | Frequency | Duration | Remarks |\n"
        "|-----|-----------|-------|------|-----------|----------|---------|\n"
        "| 1 | VYMADA 50 MG | ORAL | 1 Tab | BD (TWICE DAILY) | For 90 days | 8AM-8PM AFTER FOOD |\n"
        "| 2 | CONCOVAS 5MG TAB | ORAL | 1 Tab | Once Daily (OD) | For 90 days | 8PM AFTER FOOD |\n"
        "| 3 | DYTOR PLUS 10MG TAB | ORAL | 1 Tab | Once Daily (OD) | For 90 days | 9AM AFTER FOOD |\n"
        "| 4 | VANCE PAN DSR | ORAL | 1 Tab | Once Daily (OD) | For 90 days | 7AM BEFORE FOOD |\n"
        "| 5 | CALDIRON AM TAB | ORAL | 1 Tab | BD (TWICE DAILY) | For 90 days | 8AM-8PM AFTER FOOD |\n"
    ),
    "markdown": (
        "# OP Medical Record\n\n"
        "**Patient Name:** Mrs. B. RADHAMMA  \n"
        "**UHID:** DDCH.20044  \n"
        "**Prescription No:** OPCS124500  \n"
        "**Age/Sex:** 63 Year(s) / Female  \n"
        "**Doctor Name:** Dr. Sanjib K Sahu  \n"
        "**Referred By:** Sanjib K Sahu  \n"
        "**Facility Name:** DDH  \n"
        "**Bill Date:** 24-Feb-2026  \n"
        "**Address:** HYDERABAD Hyderabad HYDERABAD Telangana 500036\n\n"
        "---\n\n"
        "## Vitals\n"
        "| Vitals | Value |\n|---|---|\n"
        "| Systolic BP (mmHg) | 110/80 |\n"
        "| SPO2 (%) | 97 |\n"
        "| Pulse Rate (/min) | 104 |\n"
        "| Weight (Kg) | 64.0 |\n\n"
        "## Physical Examination\nNOTHING SIGNIFICANT\n\n"
        "## Lifestyle Advise\n1. CONTINUE TAKE MEDICATION\n2. Next Visit After 3 Months\n\n"
        "## Next Visit Date\n26 May 2026\n\n"
        "## Recent Investigation & Medication\nECHO-FAIR LV FUNCTION\n\n"
        "## Medication\n"
        "| Sr. | Drug Name | Route | Dose | Frequency | Duration | Remarks |\n"
        "|-----|-----------|-------|------|-----------|----------|---------|\n"
        "| 1 | VYMADA 50 MG | ORAL | 1 Tab | BD (TWICE DAILY) | For 90 days | 8AM-8PM AFTER FOOD |\n"
        "| 2 | CONCOVAS 5MG TAB | ORAL | 1 Tab | Once Daily (OD) | For 90 days | 8PM AFTER FOOD |\n"
        "| 3 | DYTOR PLUS 10MG TAB | ORAL | 1 Tab | Once Daily (OD) | For 90 days | 9AM AFTER FOOD |\n"
        "| 4 | VANCE PAN DSR | ORAL | 1 Tab | Once Daily (OD) | For 90 days | 7AM BEFORE FOOD |\n"
        "| 5 | CALDIRON AM TAB | ORAL | 1 Tab | BD (TWICE DAILY) | For 90 days | 8AM-8PM AFTER FOOD |\n"
    ),
    "structured_data": {
        "patient_name": "Mrs. B. RADHAMMA",
        "uhid": "DDCH.20044",
        "prescription_no": "OPCS124500",
        "age_sex": "63 Year(s) / Female",
        "doctor_name": "Dr. Sanjib K Sahu",
        "referred_by": "Sanjib K Sahu",
        "facility_name": "DDH",
        "bill_date": "24-Feb-2026",
        "address": "HYDERABAD Hyderabad HYDERABAD Telangana 500036",
        "vitals": {
            "systolic_bp": "110/80",
            "diastolic_bp": None,
            "spo2": "97",
            "pulse_rate": "104",
            "weight": "64.0",
            "temperature": None,
        },
        "physical_examination": "NOTHING SIGNIFICANT",
        "lifestyle_advise": ["CONTINUE TAKE MEDICATION", "Next Visit After 3 Months"],
        "next_visit_date": "26 May 2026",
        "recent_investigation": "ECHO-FAIR LV FUNCTION",
        "medications": [
            {"sr": 1, "drug_name": "VYMADA 50 MG", "route": "ORAL", "dose": "1 Tab", "frequency": "BD (TWICE DAILY)", "duration": "For 90 days", "remarks": "8AM-8PM AFTER FOOD"},
            {"sr": 2, "drug_name": "CONCOVAS 5MG TAB", "route": "ORAL", "dose": "1 Tab", "frequency": "Once Daily (OD)", "duration": "For 90 days", "remarks": "8PM AFTER FOOD"},
            {"sr": 3, "drug_name": "DYTOR PLUS 10MG TAB", "route": "ORAL", "dose": "1 Tab", "frequency": "Once Daily (OD)", "duration": "For 90 days", "remarks": "9AM AFTER FOOD"},
            {"sr": 4, "drug_name": "VANCE PAN DSR", "route": "ORAL", "dose": "1 Tab", "frequency": "Once Daily (OD)", "duration": "For 90 days", "remarks": "7AM BEFORE FOOD"},
            {"sr": 5, "drug_name": "CALDIRON AM TAB", "route": "ORAL", "dose": "1 Tab", "frequency": "BD (TWICE DAILY)", "duration": "For 90 days", "remarks": "8AM-8PM AFTER FOOD"},
        ],
    },
    "confidence": 0.97,
    "pages": 1,
    "language": "en",
}


def _safe_parse_json(raw: str) -> dict:
    """Strip markdown fences and parse JSON safely."""
    # Remove ```json ... ``` or ``` ... ``` wrappers
    cleaned = re.sub(r"```(?:json)?\s*|\s*```", "", raw).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        logger.error(f"JSON parse failed: {e}\nRaw output: {raw[:500]}")
        raise HTTPException(status_code=500, detail="Model returned invalid JSON. Try again.")

def _merge_ocr_results(results: list[dict]) -> dict:
    """Merges JSON outputs from multiple pages into a single document."""
    if not results:
        return {}
    if len(results) == 1:
        return results[0]

    merged = results[0].copy()

    # Ensure arrays exist safely
    if not isinstance(merged.get("medications"), list):
        merged["medications"] = []
    
    clinical = merged.get("clinical") or {}
    if not isinstance(clinical.get("lifestyle_advice"), list):
        clinical["lifestyle_advice"] = []
    merged["clinical"] = clinical

    if not isinstance(merged.get("confidence_scores"), dict):
        merged["confidence_scores"] = {}

    for r in results[1:]:
        # Merge medications safely
        meds = r.get("medications")
        if isinstance(meds, list):
            merged["medications"].extend(meds)

        # Merge lifestyle advice safely
        r_clinical = r.get("clinical") or {}
        adv = r_clinical.get("lifestyle_advice")
        if isinstance(adv, list):
            merged["clinical"]["lifestyle_advice"].extend(adv)

        # Merge confidence scores safely (take min confidence if field exists on multiple pages)
        r_conf = r.get("confidence_scores")
        if isinstance(r_conf, dict):
            for k, v in r_conf.items():
                if v is None:
                    continue
                if merged["confidence_scores"].get(k) is None:
                    merged["confidence_scores"][k] = v
                else:
                    merged["confidence_scores"][k] = min(merged["confidence_scores"][k], v)

        # Backfill missing root fields from subsequent pages
        for section in ["patient_info", "vitals", "clinical"]:
            r_sec = r.get(section) or {}
            m_sec = merged.get(section) or {}
            for k, v in r_sec.items():
                if not m_sec.get(k) and v:
                    m_sec[k] = v
            merged[section] = m_sec
            
    return merged

# ---------------------------------------------------------------------------
# Gemini OCR Engine
# ---------------------------------------------------------------------------
async def _ocr_with_gemini_single(contents: bytes, content_type: str, api_key: str):
    """
    Use Google Gemini Vision (gemini-2.5-flash) to extract and structure
    hospital document data into a JSON form schema.
    """
    mime_type = content_type
    if mime_type == "image/jpg":
        mime_type = "image/jpeg"

    b64_data = base64.b64encode(contents).decode("utf-8")

    request_body = {
        "contents": [
            {
                "parts": [
                    {
                        "inline_data": {
                            "mime_type": mime_type,
                            "data": b64_data,
                        }
                    },
                    {
                        "text": GEMINI_EXTRACTION_PROMPT,  # ← reference the constant
                    },
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.0,
            "maxOutputTokens": 8192,
        },
    }

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"

    async with httpx.AsyncClient(timeout=300.0) as client:
        response = await client.post(
            url,
            json=request_body,
            headers={"Content-Type": "application/json"},
        )

    if response.status_code != 200:
        error_detail = response.text[:500]
        logger.error(f"Gemini API error {response.status_code}: {error_detail}")
        raise HTTPException(
            status_code=502,
            detail=f"Gemini API error: {response.status_code}. Check your GEMINI_API_KEY.",
        )

    result = response.json()

    try:
        candidates = result.get("candidates", [])
        if not candidates:
            raise ValueError("No candidates in Gemini response")
        parts = candidates[0].get("content", {}).get("parts", [])
        raw_text = ""
        for part in parts:
            if "text" in part:
                raw_text += part["text"]
    except (IndexError, KeyError, ValueError) as e:
        logger.error(f"Failed to parse Gemini response structure: {e}")
        raise HTTPException(status_code=500, detail="Failed to parse Gemini response structure.")

    cleaned = re.sub(r"```(?:json)?\s*|\s*```", "", raw_text).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        logger.error(f"Gemini returned invalid JSON: {e}\nRaw output: {raw_text[:500]}")
        raise HTTPException(
            status_code=500,
            detail="Gemini returned malformed JSON. Try again or check document quality.",
        )

async def _ocr_with_gemini(contents: bytes, content_type: str, filename: str, api_key: str):
    """OCR with Gemini. Processes PDFs page by page sequentially and merges results."""
    if content_type == "application/pdf":
        pages = _pdf_to_images(contents)
        logger.info(f"Converted PDF to {len(pages)} page image(s) for Gemini")

        results = []
        for i, (img_bytes, img_type) in enumerate(pages):
            page_result = await _ocr_with_gemini_single(img_bytes, img_type, api_key)
            results.append(page_result)

        return _merge_ocr_results(results)
    else:
        return await _ocr_with_gemini_single(contents, content_type, api_key)


# ---------------------------------------------------------------------------
# PDF → Images helper (for OCR)
# ---------------------------------------------------------------------------
def _pdf_to_images(pdf_bytes: bytes, dpi: int = 200) -> list[tuple[bytes, str]]:
    """Convert each page of a PDF to a PNG image. Returns list of (png_bytes, 'image/png')."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    images = []
    zoom = dpi / 72
    matrix = fitz.Matrix(zoom, zoom)
    for page in doc:
        pix = page.get_pixmap(matrix=matrix)
        images.append((pix.tobytes("png"), "image/png"))
    doc.close()
    return images


# ---------------------------------------------------------------------------
# Kaggle OCR Engine (Chandra via llama.cpp OpenAI-compatible API)
# ---------------------------------------------------------------------------
async def _ocr_with_kaggle_single(
    contents: bytes,
    content_type: str,
    filename: str,
    kaggle_url: str,
    prompt: str = CHANDRA_OCR_PROMPT
) -> dict:
    """Chandra OCR → structured JSON extraction."""
    mime_type = content_type if content_type != "image/jpg" else "image/jpeg"
    b64_data = base64.b64encode(contents).decode("utf-8")
    data_url = f"data:{mime_type};base64,{b64_data}"

    request_body = {
        "model": "chandra-ocr",
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": data_url},
                    },
                    {
                        "type": "text",
                        "text": prompt,
                    },
                ],
            }
        ],
        "temperature": 0.0,   # deterministic for structured extraction
        "max_tokens": 1500,   # Avoid infinite generation loops on blank pages
    }

    try:
        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(
                f"{kaggle_url}/v1/chat/completions",
                json=request_body,
                headers={
                    "Content-Type": "application/json",
                    "ngrok-skip-browser-warning": "true",
                },
            )

        if response.status_code != 200:
            raise HTTPException(
                status_code=502,
                detail=f"Chandra OCR error: {response.status_code} — {response.text[:300]}",
            )

        result = response.json()
        raw_text = result["choices"][0]["message"]["content"]
        
        # If the CHANDRA_OCR_PROMPT was used, it implies structured JSON was requested
        if prompt == CHANDRA_OCR_PROMPT:
            return _safe_parse_json(raw_text)
        else:
            return {"text": raw_text} # Return wrapped in dict to standardise output

    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="OCR service timed out.")
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail="Cannot connect to Kaggle OCR service.")



async def _ocr_with_kaggle(contents: bytes, content_type: str, filename: str, kaggle_url: str, output_format: str, prompt: str = CHANDRA_OCR_PROMPT):
    """OCR with Chandra. Converts PDFs to images first, then processes each page."""
    if content_type == "application/pdf":
        pages = _pdf_to_images(contents)
        logger.info(f"Converted PDF to {len(pages)} page image(s)")

        results = []
        for i, (img_bytes, img_type) in enumerate(pages):
            page_result = await _ocr_with_kaggle_single(img_bytes, img_type, f"{filename}_page{i+1}.png", kaggle_url, prompt=prompt)
            results.append(page_result)

        # Single page — return directly
        if len(results) == 1:
            return results[0]

        # Multi-page — safely merge list fields if it returned JSON data, otherwise just combine the text
        if prompt == CHANDRA_OCR_PROMPT:
            return _merge_ocr_results(results)
        else:
            combined_text = "\n\n".join(r.get("text", "") for r in results)
            return {"text": combined_text}
    else:
        return await _ocr_with_kaggle_single(contents, content_type, filename, kaggle_url, prompt=prompt)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    cfg = _get_config()
    return {
        "status": "healthy",
        "ocr_engine": cfg["ocr_engine"],
        "mock_mode": cfg["mock_ocr"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def _save_output_to_file(request_id: str, filename: str, response_data: dict):
    """Save the final OCR JSON response to the output_files directory."""
    try:
        output_dir = Path("output_files")
        output_dir.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_filename = Path(filename).stem
        file_path = output_dir / f"{safe_filename}_{request_id}_{timestamp}.txt"
        
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(response_data, f, indent=2, ensure_ascii=False)
            
        logger.info(f"[{request_id}] Saved results to {file_path}")
    except Exception as e:
        logger.error(f"[{request_id}] Failed to save output to file: {e}")


@app.post("/api/ocr")
async def extract_text(
    file: UploadFile = File(...),
    output_format: str = Query(default="markdown", pattern="^(text|markdown|json|html)$"),
):
    """
    Accept a document upload and extract text.
    The OCR engine is determined by the OCR_ENGINE env var in .env.
    """
    request_id = str(uuid.uuid4())[:8]
    cfg = _get_config()
    engine = cfg["ocr_engine"]
    logger.info(f"[{request_id}] OCR request — file={file.filename}, engine={engine}")

    # --- Validate file type ---
    if file.content_type not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file.content_type}. "
                   f"Allowed: images (JPEG, PNG, WebP, TIFF, BMP) and PDFs.",
        )

    # --- Read file bytes (with size check) ---
    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {MAX_FILE_SIZE // (1024*1024)} MB.",
        )
    if len(contents) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # --- Mock override ---
    if engine == "mock" or cfg["mock_ocr"]:
        return await _handle_mock(request_id, file.filename)

    start_time = time.time()

    if engine == "gemini":
        if not cfg["gemini_api_key"]:
            raise HTTPException(status_code=503, detail="Gemini API key not configured. Set GEMINI_API_KEY in .env")

        extracted_structured_data = await _ocr_with_gemini(contents, file.content_type, file.filename, cfg["gemini_api_key"])
        processing_time = round(time.time() - start_time, 2)
        logger.info(f"[{request_id}] Gemini OCR (single phase) complete in {processing_time}s")

        response_data = {
            "id": request_id,
            "filename": file.filename,
            "text": "Extracted via Gemini", # Gemini directly extracts JSON, no raw text available
            "markdown": "Extracted via Gemini",
            "structured_data": extracted_structured_data,
            "confidence": None,
            "pages": 1,
            "language": "auto",
            "processing_time": processing_time,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        _save_output_to_file(request_id, file.filename, response_data)
        return JSONResponse(content=response_data)

    elif engine == "chandra":
        if not cfg["kaggle_url"]:
            raise HTTPException(status_code=503, detail="Kaggle OCR URL not configured. Set KAGGLE_OCR_URL in .env")

        extracted_structured_data = await _ocr_with_kaggle(contents, file.content_type, file.filename, cfg["kaggle_url"], output_format, prompt=CHANDRA_OCR_PROMPT)
        processing_time = round(time.time() - start_time, 2)
        logger.info(f"[{request_id}] Chandra OCR (single phase) complete in {processing_time}s")

        response_data = {
            "id": request_id,
            "filename": file.filename,
            "text": "Extracted via Chandra JSON", # Chandra directly extracts JSON
            "markdown": "Extracted via Chandra JSON",
            "structured_data": extracted_structured_data,
            "confidence": None,
            "pages": 1,
            "language": "auto",
            "processing_time": processing_time,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        _save_output_to_file(request_id, file.filename, response_data)
        return JSONResponse(content=response_data)
        
    elif engine == "two_phase":
        if not cfg["kaggle_url"]:
            raise HTTPException(status_code=503, detail="Kaggle OCR URL not configured. Set KAGGLE_OCR_URL in .env")
        if not cfg["gemini_api_key"]:
            raise HTTPException(status_code=503, detail="Gemini API key not configured. Set GEMINI_API_KEY in .env for two_phase mode.")

        # Phase 1: Chandra Raw OCR
        chandra_result = await _ocr_with_kaggle(contents, file.content_type, file.filename, cfg["kaggle_url"], output_format, prompt=CHANDRA_MARKDOWN_PROMPT)
        extracted_text = chandra_result.get("text", "")
        ocr_time = round(time.time() - start_time, 2)
        logger.info(f"[{request_id}] Chandra OCR (Phase 1) complete in {ocr_time}s")

        # Phase 2: Gemini Structuring
        structured = await structure_with_gemini(extracted_text, cfg["gemini_api_key"])
        structuring_time = round(time.time() - start_time, 2)
        logger.info(f"[{request_id}] Gemini Structured extraction (Phase 2) complete in {structuring_time}s (total)")

        response_data = {
            "id": request_id,
            "filename": file.filename,
            "text": extracted_text,
            "markdown": extracted_text,
            "structured_data": structured,
            "confidence": None,
            "pages": 1,
            "language": "auto",
            "processing_time": structuring_time,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        _save_output_to_file(request_id, file.filename, response_data)
        return JSONResponse(content=response_data)

    else:
        raise HTTPException(
            status_code=500,
            detail=f"Unknown OCR_ENGINE '{engine}' in .env. Use: gemini, chandra, or mock",
        )


async def _handle_mock(request_id, filename):
    """Return mock OCR response."""
    import asyncio
    logger.info(f"[{request_id}] Mock mode — returning sample response")
    await asyncio.sleep(1.5)
    response_data = {
        "id": request_id,
        "filename": filename,
        "text": MOCK_RESPONSE["text"],
        "markdown": MOCK_RESPONSE["markdown"],
        "structured_data": MOCK_RESPONSE["structured_data"],
        "confidence": MOCK_RESPONSE["confidence"],
        "pages": MOCK_RESPONSE["pages"],
        "language": MOCK_RESPONSE["language"],
        "processing_time": 1.2,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    _save_output_to_file(request_id, filename, response_data)
    return JSONResponse(content=response_data)


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
