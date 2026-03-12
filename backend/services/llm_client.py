"""
Generic async LLM client — supports any OpenAI-compatible API
and Google Gemini's native REST API.

Public API:
    vision_extract(image_bytes, mime_type, prompt, config) → str
    text_complete(prompt, config) → str
"""

from __future__ import annotations

import base64
import logging

import httpx

from config import LLMConfig

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════════
# Public API
# ═══════════════════════════════════════════════════════════════════

async def vision_extract(
    image_bytes: bytes,
    mime_type: str,
    prompt: str,
    config: LLMConfig,
) -> str:
    """
    Send an image + prompt to a vision-capable LLM and return raw text.

    Dispatches to Gemini native API or OpenAI-compatible API based on
    ``config.provider``.
    """
    if config.is_gemini:
        return await _gemini_vision(image_bytes, mime_type, prompt, config)
    return await _openai_vision(image_bytes, mime_type, prompt, config)


async def text_complete(
    prompt: str,
    config: LLMConfig,
) -> str:
    """
    Send a text-only prompt to an LLM and return raw text.

    Dispatches to Gemini native API or OpenAI-compatible API based on
    ``config.provider``.
    """
    if config.is_gemini:
        return await _gemini_text(prompt, config)
    return await _openai_text(prompt, config)


# ═══════════════════════════════════════════════════════════════════
# OpenAI-compatible implementation
# ═══════════════════════════════════════════════════════════════════

def _build_openai_headers(config: LLMConfig) -> dict[str, str]:
    """Build common headers for OpenAI-compatible requests."""
    headers: dict[str, str] = {"Content-Type": "application/json"}
    if config.api_key:
        headers["Authorization"] = f"Bearer {config.api_key}"
    # ngrok-specific header to skip browser warning page
    headers["ngrok-skip-browser-warning"] = "true"
    return headers


async def _openai_vision(
    image_bytes: bytes,
    mime_type: str,
    prompt: str,
    config: LLMConfig,
) -> str:
    """Call an OpenAI-compatible /v1/chat/completions with an image."""
    if mime_type == "image/jpg":
        mime_type = "image/jpeg"

    b64_data = base64.b64encode(image_bytes).decode("utf-8")
    data_url = f"data:{mime_type};base64,{b64_data}"

    body: dict = {
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": data_url}},
                    {"type": "text", "text": prompt},
                ],
            }
        ],
        "temperature": config.temperature,
        "max_tokens": config.max_tokens,
    }
    if config.model_name:
        body["model"] = config.model_name

    url = f"{config.api_base_url}/v1/chat/completions"

    async with httpx.AsyncClient(timeout=config.timeout) as client:
        response = await client.post(url, json=body, headers=_build_openai_headers(config))

    if response.status_code != 200:
        logger.error("OpenAI vision API error %d: %s", response.status_code, response.text[:500])
        raise RuntimeError(
            f"Vision model API error: {response.status_code}. "
            f"Check OCR_API_BASE_URL and OCR_API_KEY."
        )

    return response.json()["choices"][0]["message"]["content"]


async def _openai_text(prompt: str, config: LLMConfig) -> str:
    """Call an OpenAI-compatible /v1/chat/completions (text only)."""
    body: dict = {
        "messages": [{"role": "user", "content": prompt}],
        "temperature": config.temperature,
        "max_tokens": config.max_tokens,
    }
    if config.model_name:
        body["model"] = config.model_name

    url = f"{config.api_base_url}/v1/chat/completions"

    async with httpx.AsyncClient(timeout=config.timeout) as client:
        response = await client.post(url, json=body, headers=_build_openai_headers(config))

    if response.status_code != 200:
        logger.error("OpenAI text API error %d: %s", response.status_code, response.text[:500])
        raise RuntimeError(
            f"Text model API error: {response.status_code}. "
            f"Check LLM_API_BASE_URL and LLM_API_KEY."
        )

    return response.json()["choices"][0]["message"]["content"]


# ═══════════════════════════════════════════════════════════════════
# Gemini native REST API implementation
# ═══════════════════════════════════════════════════════════════════

_GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


async def _gemini_vision(
    image_bytes: bytes,
    mime_type: str,
    prompt: str,
    config: LLMConfig,
) -> str:
    """Call the Gemini generateContent API with an inline image."""
    if mime_type == "image/jpg":
        mime_type = "image/jpeg"

    b64_data = base64.b64encode(image_bytes).decode("utf-8")
    model = config.model_name or "gemini-2.5-flash"

    body = {
        "contents": [{
            "parts": [
                {"inline_data": {"mime_type": mime_type, "data": b64_data}},
                {"text": prompt},
            ]
        }],
        "generationConfig": {
            "temperature": config.temperature,
            "maxOutputTokens": config.max_tokens,
        },
    }

    url = f"{_GEMINI_BASE}/{model}:generateContent?key={config.api_key}"

    async with httpx.AsyncClient(timeout=config.timeout) as client:
        response = await client.post(url, json=body, headers={"Content-Type": "application/json"})

    if response.status_code != 200:
        logger.error("Gemini vision API error %d: %s", response.status_code, response.text[:500])
        raise RuntimeError(f"Gemini API error: {response.status_code}. Check API key.")

    return _extract_gemini_text(response.json())


async def _gemini_text(prompt: str, config: LLMConfig) -> str:
    """Call the Gemini generateContent API (text only)."""
    model = config.model_name or "gemini-2.5-flash"

    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": config.temperature,
            "maxOutputTokens": config.max_tokens,
            "responseMimeType": "application/json",
        },
    }

    url = f"{_GEMINI_BASE}/{model}:generateContent?key={config.api_key}"

    async with httpx.AsyncClient(timeout=config.timeout) as client:
        response = await client.post(url, json=body, headers={"Content-Type": "application/json"})

    if response.status_code != 200:
        logger.error("Gemini text API error %d: %s", response.status_code, response.text[:500])
        raise RuntimeError(f"Gemini API error: {response.status_code}. Check API key.")

    return _extract_gemini_text(response.json())


def _extract_gemini_text(result: dict) -> str:
    """Pull concatenated text out of a Gemini generateContent response."""
    candidates = result.get("candidates", [])
    if not candidates:
        raise RuntimeError("No candidates in Gemini response")

    parts = candidates[0].get("content", {}).get("parts", [])
    return "".join(p.get("text", "") for p in parts).strip()
