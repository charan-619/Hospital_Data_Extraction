"""
Structured data extraction service.

Takes raw OCR text and uses an LLM to extract structured JSON
matching the medical record schema.
"""

from __future__ import annotations

import json
import logging
import json_repair

from config import LLMConfig
from services.llm_client import text_complete
from prompts.templates import build_structuring_prompt
from pydantic import ValidationError
from models.schemas import MedicalRecord

logger = logging.getLogger(__name__)


def _flatten_llm_output(parsed: dict) -> dict:
    """
    Map the nested LLM output structure to the flat MedicalRecord schema.

    The LLM prompt asks for nested keys like ``patient_info.name``, ``clinical.lifestyle_advice``,
    ``vitals.bp_systolic``, and ``medications[].sr_no`` / ``medications[].duration_days``.
    But our Pydantic MedicalRecord uses flat top-level keys like ``patient_name``,
    ``lifestyle_advise``, ``vitals.systolic_bp``, ``medications[].sr``, ``medications[].duration``.

    This function bridges the two formats so Pydantic validation succeeds.
    """
    flat: dict = {}

    # --- Patient Info ---
    pi = parsed.get("patient_info") or {}
    flat["patient_name"] = pi.get("name") or parsed.get("patient_name")
    flat["uhid"] = pi.get("uhid") or parsed.get("uhid")
    flat["prescription_no"] = pi.get("prescription_no") or parsed.get("prescription_no")
    flat["doctor_name"] = pi.get("doctor_name") or parsed.get("doctor_name")
    flat["referred_by"] = pi.get("referred_by") or parsed.get("referred_by")
    flat["facility_name"] = pi.get("facility_name") or parsed.get("facility_name")
    flat["bill_date"] = pi.get("bill_date") or parsed.get("bill_date")
    flat["address"] = pi.get("address") or parsed.get("address")

    # Merge age + sex into age_sex
    age = pi.get("age") or parsed.get("age")
    sex = pi.get("sex") or parsed.get("sex")
    if parsed.get("age_sex"):
        flat["age_sex"] = parsed["age_sex"]
    elif age is not None:
        flat["age_sex"] = f"{age} / {sex}" if sex else str(age)
    else:
        flat["age_sex"] = None

    # --- Vitals ---
    vt = parsed.get("vitals") or {}
    flat["vitals"] = {
        "systolic_bp": _bp_str(vt.get("bp_systolic"), vt.get("bp_diastolic")) or vt.get("systolic_bp"),
        "diastolic_bp": str(vt["bp_diastolic"]) if vt.get("bp_diastolic") else vt.get("diastolic_bp"),
        "spo2": _to_str(vt.get("spo2")),
        "pulse_rate": _to_str(vt.get("pulse_rate")),
        "weight": _to_str(vt.get("weight")),
        "temperature": _to_str(vt.get("temperature")),
    }

    # --- Clinical ---
    cl = parsed.get("clinical") or {}
    flat["physical_examination"] = cl.get("physical_examination") or parsed.get("physical_examination")
    flat["recent_investigation"] = cl.get("recent_investigation") or parsed.get("recent_investigation")
    flat["next_visit_date"] = cl.get("next_visit_date") or parsed.get("next_visit_date")

    # Handle both "lifestyle_advice" (LLM prompt) and "lifestyle_advise" (Pydantic model)
    advice = cl.get("lifestyle_advice") or cl.get("lifestyle_advise") or parsed.get("lifestyle_advise") or []
    flat["lifestyle_advise"] = advice if isinstance(advice, list) else [advice]

    # --- Medications ---
    raw_meds = parsed.get("medications") or []
    flat_meds = []
    for m in raw_meds:
        flat_meds.append({
            "sr": m.get("sr_no") or m.get("sr"),
            "drug_name": m.get("drug_name", ""),
            "route": m.get("route"),
            "dose": m.get("dose"),
            "frequency": m.get("frequency"),
            "duration": _duration_str(m.get("duration_days")) or m.get("duration"),
            "remarks": m.get("remarks"),
        })
    flat["medications"] = flat_meds

    # --- Metadata ---
    flat["signed_by"] = parsed.get("signed_by")
    flat["source_type"] = parsed.get("source_type")
    flat["confidence_scores"] = parsed.get("confidence_scores") or {}

    return flat


def _to_str(val) -> str | None:
    """Convert any value to a string, or None if empty."""
    if val is None:
        return None
    return str(val)


def _bp_str(systolic, diastolic) -> str | None:
    """Build a combined BP string like '110/80'."""
    if systolic is not None and diastolic is not None:
        return f"{systolic}/{diastolic}"
    if systolic is not None:
        return str(systolic)
    return None


def _duration_str(days) -> str | None:
    """Convert duration_days integer to a human-readable string."""
    if days is None:
        return None
    return f"For {days} days"


async def structure_with_llm(ocr_text: str, config: LLMConfig) -> dict | None:
    """
    Send raw OCR text to an LLM and get back structured JSON
    matching the MedicalRecord schema.

    Args:
        ocr_text: Raw text extracted by the OCR vision model.
        config: LLM configuration for the structuring model.

    Returns:
        Validated dict on success, or ``None`` on failure.
    """
    if not ocr_text:
        return None

    prompt = build_structuring_prompt(ocr_text)

    try:
        raw_json = await text_complete(prompt, config)
        raw_json = raw_json.strip()

        # Strip markdown code fences if present (safety fallback)
        if raw_json.startswith("```"):
            lines = raw_json.split("\n")
            lines = [line for line in lines if not line.strip().startswith("```")]
            raw_json = "\n".join(lines)

        
        parsed = json_repair.loads(raw_json)

        logger.info("Parsed structured data: %s", parsed)

        # Flatten nested LLM output → flat Pydantic schema
        flattened = _flatten_llm_output(parsed)
        
        try:
            record = MedicalRecord.model_validate(flattened)
            return record.model_dump()
        except ValidationError as ve:
            logger.warning("Pydantic validation failed for structured data, returning unvalidated: %s", ve)
            # Return the flattened dict anyway so the UI can still show what we got
            return flattened

    except json.JSONDecodeError as e:
        logger.error("Failed to parse structured JSON from LLM: %s\nRaw content: %s", e, raw_json[:1000])
        return None
    except RuntimeError as e:
        logger.error("LLM API call failed during structuring: %s", e)
        return None
    except Exception as e:
        logger.error("Unexpected error during structured extraction: %s", e, exc_info=True)
        return None
