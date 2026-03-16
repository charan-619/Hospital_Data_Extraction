# 🏥 Chandra OCR — Medical Document Extraction

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![React](https://img.shields.io/badge/Frontend-React-61dafb.svg)](https://reactjs.org/)

A **production-grade, model-agnostic** system for extracting structured data from medical prescriptions and hospital documents. Chandra OCR bridges the gap between raw medical images and high-fidelity structured data, supporting multiple vision models and professional PDF exports.

---

## ✨ Key Features

*   **Model-Agnostic Engine** — Support for Google Gemini, OpenAI-compatible APIs, Groq, local llama.cpp, and more.
*   **Intelligent Pipelines**
    *   **Single-Phase**: Direct Image → JSON via high-end vision models.
    *   **Two-Phase**: Image → Text (Vision) followed by Text → JSON (LLM) for precise structuring.
*   **Professional PDF Export** — Server-side PDF generation using **ReportLab** for pixel-perfect medical reports.
*   **Multi-Page Support** — Handles complex PDFs and multi-page images with automatic merging.
*   **Vibrant UI** — Modern React-based dashboard with real-time editing and side-by-side document comparison.
*   **Pydantic Validation** — Every extraction is validated against a strict medical schema with confidence scores.

---

## 📁 Project Architecture

```text
├── backend/                  # Python FastAPI Service
│   ├── services/             # Core logic (OCR, Structurer, PDF Export)
│   ├── prompts/              # Optimized model-agnostic templates
│   ├── models/               # Pydantic schemas (MedicalRecord, Vitals, etc.)
│   └── requirements.txt      # Backend dependencies
│
├── frontend/                 # React + Vite Application
│   ├── src/components/       # UI Components (Results Panel, OCR Viewer)
│   └── index.css             # High-performance, tailored animations/styles
│
└── .env                      # Global configuration (providers, keys, modes)
```

---

## 🔧 Technical Stack

| Category | Technologies |
|----------|--------------|
| **Backend** | Python, FastAPI, Pydantic, ReportLab, io (Streaming) |
| **Frontend** | React, Vite, Lucide-React, CSS3 (Custom Design System) |
| **Logic** | Asynchronous execution, Two-Phase LLM Pipeline |
| **OCR/AI** | Gemini 1.5/2.0, OpenAI-compatible Vision Models |

---

## 🚀 Getting Started

### 1. Backend Setup (Python 3.10+)

```bash
# Navigate to backend
cd backend

# Create & activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: .\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure Environment
cp .env.example .env
# Edit .env with your Google Gemini or OpenAI API keys
```

### 2. Frontend Setup (Node 16+)

```bash
# Navigate to frontend
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

### 3. Running the App
- Start the backend: `uvicorn main:app --port 8000 --reload`
- Open the frontend: [http://localhost:5173](http://localhost:5173)

---

## ⚙️ Configuration (.env)

| Variable | Description |
|----------|-------------|
| `PIPELINE_MODE` | `single_phase` (Direct) \| `two_phase` (Vision+Text) \| `mock` (Testing) |
| `OCR_PROVIDER` | `gemini` or `openai` |
| `OCR_MODEL_NAME` | The model identifier (e.g., `gemini-2.0-flash-exp`) |
| `LLM_PROVIDER` | Provider for text structuring (used in `two_phase`) |

---

## 📡 API Reference

### `POST /api/ocr`
Extracts structured data from an uploaded file.
- **Request**: `multipart/form-data` with a `file` field.
- **Response**: JSON object containing `structured_data`, `extracted_text`, and `pages`.

### `POST /api/export-pdf`
Generates a professional medical PDF report.
- **Request**: JSON body with medical data.
- **Response**: Binary binary stream (`application/pdf`).

### `GET /api/health`
Checks system status and active providers.

---

## 🏗️ Core Decisions

- **Server-Side PDF Generation**: Moved from frontend captures to `ReportLab` for consistent layout and Unicode character support (e.g., medical symbols).
- **Two-Phase Structuring**: Implemented to allow using fast vision models for OCR and powerful text models for complex logic.
- **Design System**: A custom "pitch-black" palette with neon accents and high-performance glassmorphism for a premium feel.

---

## 📝 License

Distributed under the **MIT License**.
