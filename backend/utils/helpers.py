"""
Shared utility functions — JSON parsing, result merging, file output.
"""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime
from pathlib import Path

from fastapi import HTTPException

logger = logging.getLogger(__name__)

def save_uploaded_file(contents: bytes, filename: str, request_id: str, upload_dir: str = "uploads") -> str:
    """Save the uploaded file for frontend static serving."""
    try:
        out = Path(upload_dir)
        out.mkdir(exist_ok=True)
        
        safe_name = Path(filename).name.replace(" ", "_")
        file_path = out / f"{request_id}_{safe_name}"
        
        with open(file_path, "wb") as f:
            f.write(contents)
            
        return f"/{upload_dir}/{file_path.name}"
    except Exception as e:
        logger.error("[%s] Failed to save uploaded file: %s", request_id, e)
        return ""


def safe_parse_json(raw: str) -> dict:
    """
    Strip markdown fences and parse JSON safely.

    Raises:
        HTTPException(500): If JSON is malformed.
    """
    cleaned = re.sub(r"```(?:json)?\s*|\s*```", "", raw).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        logger.error("JSON parse failed: %s\nRaw output: %s", e, raw[:500])
        raise HTTPException(
            status_code=500,
            detail="Model returned invalid JSON. Try again.",
        )


def merge_ocr_results(results: list[dict]) -> dict:
    """
    Merge structured JSON outputs from multiple PDF pages into one document.

    Strategy:
      • Medications and lifestyle advice are concatenated.
      • Confidence scores use the minimum across pages.
      • Missing fields are backfilled from subsequent pages.
    """
    if not results:
        return {}
    if len(results) == 1:
        return results[0]

    merged = results[0].copy()

    # Ensure arrays exist
    if not isinstance(merged.get("medications"), list):
        merged["medications"] = []

    clinical = merged.get("clinical") or {}
    if not isinstance(clinical.get("lifestyle_advice"), list):
        clinical["lifestyle_advice"] = []
    merged["clinical"] = clinical

    if not isinstance(merged.get("confidence_scores"), dict):
        merged["confidence_scores"] = {}

    for r in results[1:]:
        # Medications
        meds = r.get("medications")
        if isinstance(meds, list):
            merged["medications"].extend(meds)

        # Lifestyle advice
        r_clinical = r.get("clinical") or {}
        adv = r_clinical.get("lifestyle_advice")
        if isinstance(adv, list):
            merged["clinical"]["lifestyle_advice"].extend(adv)

        # Confidence scores (min across pages)
        r_conf = r.get("confidence_scores")
        if isinstance(r_conf, dict):
            for k, v in r_conf.items():
                if v is None:
                    continue
                existing = merged["confidence_scores"].get(k)
                merged["confidence_scores"][k] = (
                    v if existing is None else min(existing, v)
                )

        # Backfill missing section fields
        for section in ("patient_info", "vitals", "clinical"):
            r_sec = r.get(section) or {}
            m_sec = merged.get(section) or {}
            for k, v in r_sec.items():
                if not m_sec.get(k) and v:
                    m_sec[k] = v
            merged[section] = m_sec

    return merged


def save_output_to_file(
    request_id: str,
    filename: str,
    response_data: dict,
    output_dir: str = "output_files",
) -> None:
    """Persist the final OCR JSON response to disk."""
    try:
        out = Path(output_dir)
        out.mkdir(exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = Path(filename).stem
        file_path = out / f"{safe_name}_{request_id}_{timestamp}.txt"

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(response_data, f, indent=2, ensure_ascii=False)

        logger.info("[%s] Saved results to %s", request_id, file_path)
    except Exception as e:
        logger.error("[%s] Failed to save output: %s", request_id, e)
