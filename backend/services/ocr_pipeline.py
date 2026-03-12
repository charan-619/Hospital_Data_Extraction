"""
OCR pipeline orchestration service.

Handles single-phase and two-phase pipelines, PDF page splitting,
and multi-page result merging.
"""

from __future__ import annotations

import logging
import os
import re


from config import AppConfig
from services.llm_client import vision_extract
from services.pdf_service import pdf_to_images
from services.structurer import structure_with_llm, _flatten_llm_output
from prompts.templates import VISION_JSON_PROMPT, VISION_MARKDOWN_PROMPT
from utils.helpers import safe_parse_json, merge_ocr_results
from utils.text_cleaner import html_to_markdown

logger = logging.getLogger(__name__)

logger.info("Pipeline PID: %s", os.getpid())
# ═══════════════════════════════════════════════════════════════════
# Public API
# ═══════════════════════════════════════════════════════════════════

async def run_pipeline(
    contents: bytes,
    content_type: str,
    filename: str,
    config: AppConfig,
) -> dict:
    """
    Execute the full OCR pipeline based on ``config.pipeline_mode``.

    Args:
        contents: Raw file bytes (image or PDF).
        content_type: MIME type of the uploaded file.
        filename: Original filename.
        config: Application configuration.

    Returns:
        dict with keys: ``structured_data``, ``extracted_text``.

    Raises:
        RuntimeError: If the LLM call fails.
        HTTPException: If JSON parsing fails.
    """
    logger.info("CALLING PIPELINE")

    if config.pipeline_mode == "single_phase":
        return await _single_phase(contents, content_type, filename, config)
    elif config.pipeline_mode == "two_phase":
        return await _two_phase(contents, content_type, filename, config)
    else:
        raise ValueError(f"Unknown PIPELINE_MODE: '{config.pipeline_mode}'")


# ═══════════════════════════════════════════════════════════════════
# Single-phase: Vision model → structured JSON
# ═══════════════════════════════════════════════════════════════════

async def _single_phase(
    contents: bytes,
    content_type: str,
    filename: str,
    config: AppConfig,
) -> dict:
    """Vision model extracts structured JSON directly from the image."""
    result = await _ocr_document(
        contents, content_type, filename,
        VISION_JSON_PROMPT, config,
    )
    # Flatten the nested LLM output to match the flat Pydantic schema
    raw_data = result["structured_data"]
    if isinstance(raw_data, dict):
        from models.schemas import MedicalRecord
        try:
            flattened = _flatten_llm_output(raw_data)
            record = MedicalRecord.model_validate(flattened)
            structured = record.model_dump()
        except Exception as e:
            logger.warning("Single-phase flatten failed, using raw: %s", e)
            structured = raw_data
    else:
        structured = raw_data
    return {
        "structured_data": structured,
        "extracted_text": "Extracted via single-phase OCR",
        "pages": result["pages"],
    }


def clean_repeated_chars(text: str) -> str:
    # limit repeated dots
    text = re.sub(r"\.{10,}", ".........", text)

    # limit repeated dashes
    text = re.sub(r"-{10,}", "---------", text)

    # limit repeated underscores
    text = re.sub(r"_{10,}", "_________", text)

    return text


# ═══════════════════════════════════════════════════════════════════
# Two-phase: Vision → raw text, then LLM → structured JSON
# ═══════════════════════════════════════════════════════════════════

async def _two_phase(
    contents: bytes,
    content_type: str,
    filename: str,
    config: AppConfig,
) -> dict:

    phase1_result = await _ocr_document(
        contents, content_type, filename,
        VISION_MARKDOWN_PROMPT, config,
    )

    extracted_text = (
    phase1_result["structured_data"].get("text", "")
    if isinstance(phase1_result["structured_data"], dict)
    else str(phase1_result["structured_data"])
    )

    logger.info("Combined OCR text length: %d", len(extracted_text))


    combined_text = html_to_markdown(extracted_text)
    combined_text = clean_repeated_chars(combined_text)

    logger.info("Markdown text:\n%s", combined_text[:1000])

    structured_data = await structure_with_llm(combined_text, config.llm)

    return {
        "structured_data": structured_data,
        "extracted_text": combined_text,
        "pages": phase1_result["pages"],
    }

# ═══════════════════════════════════════════════════════════════════
# Internal helpers
# ═══════════════════════════════════════════════════════════════════

async def _ocr_single_image(
    image_bytes: bytes,
    mime_type: str,
    prompt: str,
    config: AppConfig,
) -> dict | str:
    """Run OCR on a single image."""
    raw = await vision_extract(image_bytes, mime_type, prompt, config.ocr)

    if prompt == VISION_JSON_PROMPT:
        return safe_parse_json(raw)
    return {"text": raw}


async def _ocr_document(
    contents: bytes,
    content_type: str,
    filename: str,
    prompt: str,
    config: AppConfig,
) -> dict:
    """Run OCR on a document (image or multi-page PDF)."""
    if content_type == "application/pdf":
        pages = pdf_to_images(contents)
        logger.info("Converted PDF to %d page image(s)", len(pages))

        ocr_results = []
        page_images = []
        for i, (img_bytes, img_type) in enumerate(pages):
            result = await _ocr_single_image(img_bytes, img_type, prompt, config)
            ocr_results.append(result)
            page_images.append((img_bytes, img_type))
        
        logger.info("OCR page results: %s", ocr_results)
        for i, r in enumerate(ocr_results):
            logger.info("Page %d text length: %d", i+1, len(str(r)))

        if len(ocr_results) == 1:
            final_data = ocr_results[0]
        elif prompt == VISION_JSON_PROMPT:
            final_data = merge_ocr_results(ocr_results)
        else:
            texts = []

            for i, r in enumerate(ocr_results):
                text = r.get("text") if isinstance(r, dict) else str(r)

                if not text:
                    logger.warning("OCR returned empty text for page %d", i + 1)
                    continue

                texts.append(text)

            combined = "\n\n".join(texts)
            final_data = {"text": combined}
        
        return {
            "structured_data": final_data,
            "pages": page_images,
        }

    # Single image case
    result = await _ocr_single_image(contents, content_type, prompt, config)
    return {
        "structured_data": result,
        "pages": [(contents, content_type)],
    }
