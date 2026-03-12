"""
Typed configuration loaded from .env — hot-reloaded on every request.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

_ENV_PATH = Path(__file__).resolve().parent.parent / ".env"


@dataclass(frozen=True)
class LLMConfig:
    """Configuration for a single LLM endpoint (OCR or text structuring)."""

    provider: str = "openai"              # "openai" | "gemini"
    api_base_url: str = ""                # e.g. https://your-ngrok.ngrok-free.dev
    model_name: str = ""                  # e.g. chandra-ocr, gemini-2.5-flash
    api_key: str = ""
    temperature: float = 0.1
    max_tokens: int = 4096
    timeout: float = 300.0

    @property
    def is_gemini(self) -> bool:
        return self.provider.lower() == "gemini"


@dataclass(frozen=True)
class AppConfig:
    """Top-level application configuration."""

    pipeline_mode: str = "single_phase"   # "single_phase" | "two_phase" | "mock"
    mock_ocr: bool = False
    ocr: LLMConfig = field(default_factory=LLMConfig)
    llm: LLMConfig = field(default_factory=LLMConfig)


def get_config() -> AppConfig:
    """
    Re-read .env on every call so changes take effect without restart.
    Returns a fully typed AppConfig.
    """
    load_dotenv(_ENV_PATH, override=True)

    ocr = LLMConfig(
        provider=os.getenv("OCR_PROVIDER", "openai").strip(),
        api_base_url=os.getenv("OCR_API_BASE_URL", "").strip().rstrip("/"),
        model_name=os.getenv("OCR_MODEL_NAME", "").strip(),
        api_key=os.getenv("OCR_API_KEY", "").strip(),
        temperature=float(os.getenv("OCR_TEMPERATURE", "0.1")),
        max_tokens=int(os.getenv("OCR_MAX_TOKENS", "4096")),
        timeout=float(os.getenv("OCR_TIMEOUT", "300.0")),
    )

    llm = LLMConfig(
        provider=os.getenv("LLM_PROVIDER", "openai").strip(),
        api_base_url=os.getenv("LLM_API_BASE_URL", "").strip().rstrip("/"),
        model_name=os.getenv("LLM_MODEL_NAME", "").strip(),
        api_key=os.getenv("LLM_API_KEY", "").strip(),
        temperature=float(os.getenv("LLM_TEMPERATURE", "0.1")),
        max_tokens=int(os.getenv("LLM_MAX_TOKENS", "4096")),
        timeout=float(os.getenv("LLM_TIMEOUT", "120.0")),
    )

    return AppConfig(
        pipeline_mode=os.getenv("PIPELINE_MODE", "single_phase").strip().lower(),
        mock_ocr=os.getenv("MOCK_OCR", "false").strip().lower() == "true",
        ocr=ocr,
        llm=llm,
    )
