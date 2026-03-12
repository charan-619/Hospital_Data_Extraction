# 🏥 Medical Document OCR Backend

A **production-grade, model-agnostic** backend for extracting structured data from medical prescriptions and hospital documents. Works with **any** OpenAI-compatible vision model or Google Gemini — swap models by editing `.env`, no code changes needed.

---

## ✨ Features

- **Model-agnostic** — Kaggle/ngrok, Groq, GitHub Models, local llama.cpp, Gemini, or any OpenAI-compatible API
- **Two pipeline modes** — single-phase (image → JSON) or two-phase (image → text → JSON)
- **Multi-page PDF** support with automatic page splitting and result merging
- **Hot-reload config** — change `.env` without restarting the server
- **Structured extraction** with Pydantic validation and per-field confidence scores
- **React frontend** included for document upload and visualization

---

## 📁 Project Structure

```
├── .env                        # Configuration (providers, models, keys)
├── .env.example                # Documented config template
│
├── backend/
│   ├── main.py                 # FastAPI app — routes only (~200 lines)
│   ├── config.py               # Typed configuration from .env
│   │
│   ├── services/               # Business logic layer
│   │   ├── llm_client.py       # Generic async LLM client (OpenAI + Gemini)
│   │   ├── ocr_pipeline.py     # Pipeline orchestration (single/two-phase)
│   │   ├── structurer.py       # Text → structured JSON via LLM
│   │   └── pdf_service.py      # PDF → images conversion
│   │
│   ├── models/
│   │   └── schemas.py          # Pydantic data models (MedicalRecord, etc.)
│   │
│   ├── prompts/
│   │   └── templates.py        # Model-agnostic prompt templates
│   │
│   ├── utils/
│   │   └── helpers.py          # JSON parsing, result merging, file I/O
│   │
│   └── requirements.txt
│
└── frontend/                   # React + Vite UI
    └── src/
```

---

## 🔧 How It Works

```
┌─────────────────────────────────────────────────────────┐
│                    .env Configuration                    │
│  PIPELINE_MODE  │  OCR_*  (Vision Model)  │  LLM_*     │
└────────┬────────┴────────────┬─────────────┴────┬───────┘
         │                     │                  │
    ┌────▼────┐         ┌──────▼──────┐     ┌─────▼─────┐
    │ config  │         │ llm_client  │     │ llm_client│
    │  .py    │         │ (vision)    │     │  (text)   │
    └────┬────┘         └──────┬──────┘     └─────┬─────┘
         │                     │                  │
    ┌────▼─────────────────────▼──────────────────▼─────┐
    │              services/ocr_pipeline.py              │
    │                                                    │
    │  single_phase: image ──► Vision LLM ──► JSON      │
    │  two_phase:    image ──► Vision LLM ──► text      │
    │                          text  ──► Text LLM ──► JSON│
    └────────────────────────────┬───────────────────────┘
                                 │
    ┌────────────────────────────▼───────────────────────┐
    │                   main.py (FastAPI)                 │
    │            POST /api/ocr  │  GET /api/health       │
    └────────────────────────────────────────────────────┘
```

### Pipeline Modes

| Mode | How it works | Best for |
|------|-------------|----------|
| `single_phase` | Vision model extracts structured JSON directly from the image | Fast, good models (Gemini, GPT-4o) |
| `two_phase` | Vision model extracts raw text, then a text LLM structures it | Weaker vision models + strong text LLM |
| `mock` | Returns sample data without calling any API | Frontend development & testing |

---

## 🚀 Quick Start

### 1. Install dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 2. Configure `.env`

Copy the example and edit with your settings:

```bash
cp .env.example .env
```

### 3. Start the server

```bash
cd backend
python main.py
# or
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 4. Start the frontend (optional)

```bash
cd frontend
npm install
npm run dev
```

---

## ⚙️ Configuration

All configuration is via environment variables in `.env`:

### Pipeline

| Variable | Values | Description |
|----------|--------|-------------|
| `PIPELINE_MODE` | `single_phase`, `two_phase`, `mock` | Processing pipeline to use |
| `MOCK_OCR` | `true` / `false` | Force mock mode regardless of pipeline |

### OCR (Vision Model)

| Variable | Example | Description |
|----------|---------|-------------|
| `OCR_PROVIDER` | `openai` or `gemini` | API protocol to use |
| `OCR_API_BASE_URL` | `https://your-url.ngrok-free.dev` | Base URL (not needed for Gemini) |
| `OCR_MODEL_NAME` | `chandra-ocr` | Model identifier |
| `OCR_API_KEY` | `sk-...` or `gsk_...` | API key (if required) |
| `OCR_TEMPERATURE` | `0.1` | Sampling temperature |
| `OCR_MAX_TOKENS` | `4096` | Maximum output tokens |
| `OCR_TIMEOUT` | `300.0` | Request timeout (seconds) |

### LLM (Text Structuring — used in `two_phase` mode)

Same variables as OCR but prefixed with `LLM_` instead of `OCR_`.

---

## 🔌 Provider Examples

### Kaggle/ngrok (Chandra OCR)
```env
OCR_PROVIDER=openai
OCR_API_BASE_URL=https://your-url.ngrok-free.dev
OCR_MODEL_NAME=chandra-ocr
```

### Groq Cloud
```env
OCR_PROVIDER=openai
OCR_API_BASE_URL=https://api.groq.com/openai/v1
OCR_MODEL_NAME=meta-llama/llama-4-scout-17b-16e-instruct
OCR_API_KEY=gsk_your_key_here
```

### Google Gemini (native)
```env
OCR_PROVIDER=gemini
OCR_MODEL_NAME=gemini-2.5-flash
OCR_API_KEY=your-gemini-key
```

### GitHub Models
```env
OCR_PROVIDER=openai
OCR_API_BASE_URL=https://models.github.ai/inference
OCR_MODEL_NAME=openai/gpt-4o
OCR_API_KEY=your-github-token
```

### Local llama.cpp
```env
OCR_PROVIDER=openai
OCR_API_BASE_URL=http://localhost:8080
OCR_MODEL_NAME=
```

---

## 📡 API Reference

### `GET /api/health`

Returns current configuration and server status.

```json
{
  "status": "healthy",
  "pipeline_mode": "two_phase",
  "ocr_provider": "openai",
  "ocr_model": "chandra-ocr",
  "llm_provider": "gemini",
  "llm_model": "gemini-2.5-flash"
}
```

### `POST /api/ocr`

Upload a document (image or PDF) and get structured medical data.

**Request:** `multipart/form-data` with `file` field

**Response:**
```json
{
  "id": "a1b2c3d4",
  "filename": "prescription.pdf",
  "text": "raw extracted text...",
  "markdown": "formatted text...",
  "structured_data": {
    "patient_info": { "name": "...", "uhid": "..." },
    "vitals": { "bp_systolic": 110, "weight": 64.0 },
    "medications": [{ "drug_name": "...", "dose": "1 Tab" }],
    "confidence_scores": { "patient_info.name": 0.95 }
  },
  "processing_time": 3.42
}
```

---

## 🏗️ Architecture Decisions

| Decision | Rationale |
|----------|-----------|
| **Provider dispatch in `llm_client`** | Single module handles all provider differences; new providers = zero code changes |
| **Pipeline in `ocr_pipeline`** | Orchestration logic isolated from routes; easy to add new pipeline modes |
| **Hot-reload `.env`** | Config re-read per request — change models without server restart |
| **Pydantic validation** | Structured output validated against schema before returning to frontend |
| **`utils/helpers.py`** | Pure functions (no state) for JSON parsing/merging — easily testable |

---

## 📝 License

MIT
