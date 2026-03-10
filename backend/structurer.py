"""
Structured data extraction service.
Takes raw OCR text and uses Gemini to extract structured JSON
matching the MedicalRecord Pydantic schema.
"""

import json
import logging
import base64

import httpx

from pydantic_models.models import MedicalRecord

logger = logging.getLogger("chandra-ocr-backend")

# The JSON schema prompt — instructs Gemini to output structured data
_SCHEMA_DESCRIPTION = """
{
  "patient_name": "string or null",
  "uhid": "string or null",
  "prescription_no": "string or null",
  "age_sex": "string or null — e.g. '63 Year(s) / Female'",
  "doctor_name": "string or null",
  "referred_by": "string or null",
  "facility_name": "string or null",
  "bill_date": "string or null — e.g. '24-Feb-2026'",
  "address": "string or null",
  "vitals": {
    "systolic_bp": "string or null — e.g. '110/80'",
    "diastolic_bp": "string or null",
    "spo2": "string or null — e.g. '97'",
    "pulse_rate": "string or null — e.g. '104'",
    "weight": "string or null — e.g. '64.0'",
    "temperature": "string or null"
  },
  "physical_examination": "string or null — examination findings text",
  "lifestyle_advise": ["string", "..."],
  "next_visit_date": "string or null — e.g. '26 May 2026'",
  "recent_investigation": "string or null — investigation results text",
  "medications": [
    {
      "sr": "integer or null",
      "drug_name": "string — name of the drug",
      "route": "string or null — e.g. 'ORAL'",
      "dose": "string or null — e.g. '1 Tab'",
      "frequency": "string or null — e.g. 'Once Daily (OD)', 'BD (TWICE DAILY)'",
      "duration": "string or null — e.g. 'For 90 days'",
      "remarks": "string or null — timing/instructions, e.g. '8AM-8PM AFTER FOOD'"
    }
  ],
  "signed_by": "string or null",
  "source_type": "string or null — e.g. 'printed' or 'handwritten'",
  "confidence_scores": "object or null — mapping field paths to 0.0-1.0 floats from original OCR"
}
""".strip()


def _build_structuring_prompt(ocr_text: str) -> str:
    """Build the prompt that asks Gemini to extract structured data from OCR text."""
    return f"""You are a precise medical document data extractor. Given the following OCR-extracted text from a medical record/prescription, extract ALL available information into a structured JSON object.

IMPORTANT RULES:
1. Output ONLY valid JSON — no markdown, no code fences, no explanations.
2. Use null for any field that is not present in the text.
3. Extract ALL medications into the medications array, preserving serial numbers.
4. Keep values exactly as they appear in the source text (do not convert units or reformat dates).
5. For lifestyle_advise, put each advice item as a separate string in the array.
6. If vitals section exists, extract each vital sign value.
7. Preserve the "confidence_scores", "signed_by", and "source_type" fields exactly as they exist in the OCR source.

OUTPUT JSON SCHEMA:
{_SCHEMA_DESCRIPTION}

--- OCR TEXT START ---
{ocr_text}
--- OCR TEXT END ---

Output the JSON now:"""


async def structure_with_gemini(ocr_text: str, api_key: str) -> dict | None:
    """
    Send raw OCR text to Gemini and get back structured JSON
    matching the MedicalRecord schema.

    Returns the validated dict on success, or None on failure.
    """
    if not ocr_text or not api_key:
        return None

    prompt = _build_structuring_prompt(ocr_text)

    request_body = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.05,
            "maxOutputTokens": 4096,
            "responseMimeType": "application/json",
        },
    }

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                url,
                json=request_body,
                headers={"Content-Type": "application/json"},
            )

        if response.status_code != 200:
            logger.warning(f"Gemini structuring API error {response.status_code}: {response.text[:300]}")
            return None

        result = response.json()

        # Extract text from Gemini response
        candidates = result.get("candidates", [])
        if not candidates:
            logger.warning("No candidates in Gemini structuring response")
            return None

        parts = candidates[0].get("content", {}).get("parts", [])
        raw_json = ""
        for part in parts:
            if "text" in part:
                raw_json += part["text"]

        raw_json = raw_json.strip()

        # Strip markdown code fences if present (safety fallback)
        if raw_json.startswith("```"):
            lines = raw_json.split("\n")
            # Remove first and last lines (```json and ```)
            lines = [l for l in lines if not l.strip().startswith("```")]
            raw_json = "\n".join(lines)

        # Parse and validate with Pydantic
        parsed = json.loads(raw_json)
        record = MedicalRecord.model_validate(parsed)
        return record.model_dump()

    except json.JSONDecodeError as e:
        logger.warning(f"Failed to parse structured JSON from Gemini: {e}")
        return None
    except Exception as e:
        logger.warning(f"Structured extraction failed: {e}")
        return None
