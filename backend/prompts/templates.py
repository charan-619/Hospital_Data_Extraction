"""
Model-agnostic prompt templates for OCR and structuring pipelines.

Constants:
    VISION_JSON_PROMPT       — single-phase: image → structured JSON
    VISION_MARKDOWN_PROMPT   — two-phase step 1: image → raw markdown text

Functions:
    build_structuring_prompt — two-phase step 2: raw text → structured JSON
"""

# ═══════════════════════════════════════════════════════════════════
# Single-phase: Vision model extracts structured JSON directly
# ═══════════════════════════════════════════════════════════════════

VISION_JSON_PROMPT = """You are an expert medical document data extractor specializing in Indian hospital prescriptions, both typed and handwritten.

Your task: Extract all medical information and return a single valid JSON object.

FIELD EXTRACTION HINTS (Indian hospital documents):
- bill_date / date: Look for "Bill Date", "Date", "Dt." — may appear as "24-Feb-2026" or "24/2/26" → normalize to DD-Mon-YYYY
- patient_name: Look for "Patient Name", "Name", or the first prominent name on the form
- uhid: Look for "UHID", "OP No", "Patient ID", "Card No", "MR No"
- prescription_no: Look for "Prescription No", "OP No", "Rx No"
- age + sex: Look for "Age/Sex", written as "63/F" or "63 Years / Female" → age as integer, sex as string
- doctor_name: Look for "Doctor", "Dr.", "Consulting Doctor"
- facility_name: Look for hospital/clinic name in the header or letterhead
- bp_systolic / bp_diastolic: Look for "BP", "B.P" written as "110/80" → split into two numbers
- pulse_rate: Look for "PR", "Pulse", "P.R", "HR"
- spo2: Look for "SpO2", "O2 Sat", "SpO2%"
- weight: Look for "Wt", "Weight", "WT"
- medications: Numbered drug list or table — capture drug name, dose, frequency, duration, route, remarks per row
- next_visit_date: Look for "Next Visit", "Follow Up", "Review After", "Next Appointment"
- signed_by: Look for "Signed by", name near a signature

EXTRACTION RULES:
1. Read ALL text carefully including handwritten portions
2. age, bp_systolic, bp_diastolic, spo2, pulse_rate, weight → always numbers, never strings
3. duration_days → integer only (e.g., "For 90 days" → 90)
4. All dates → DD-Mon-YYYY format (e.g., 24/2/26 → 24-Feb-2026)
5. source_type → "typed", "handwritten", or "mixed"
6. For unclear handwritten text, append "(unclear)" to your best guess
7. Each medication is a separate object in the array
8. Add a "confidence_scores" dictionary mapping each extracted field path (e.g. "patient_info.name", "medications.0.drug_name") to a float (0.0-1.0).

CRITICAL: Output ONLY raw JSON. No markdown fences, no backticks, no explanation.

{
  "patient_info": {
    "name": null,
    "uhid": null,
    "age": null,
    "sex": null,
    "doctor_name": null,
    "referred_by": null,
    "facility_name": null,
    "bill_date": null,
    "prescription_no": null
  },
  "vitals": {
    "bp_systolic": null,
    "bp_diastolic": null,
    "spo2": null,
    "pulse_rate": null,
    "weight": null
  },
  "clinical": {
    "physical_examination": null,
    "recent_investigation": null,
    "lifestyle_advice": [],
    "next_visit_date": null
  },
  "medications": [
    {
      "sr_no": null,
      "drug_name": null,
      "route": null,
      "dose": null,
      "frequency": null,
      "duration_days": null,
      "remarks": null
    }
  ],
  "signed_by": null,
  "source_type": null,
  "confidence_scores": {
    "patient_info.name": 0.99,
    "patient_info.age": 0.95,
    "vitals.bp_systolic": 0.85,
    "medications.0.drug_name": 0.90
  }
}"""


# ═══════════════════════════════════════════════════════════════════
# Two-phase step 1: Vision model extracts raw markdown text
# ═══════════════════════════════════════════════════════════════════

VISION_MARKDOWN_PROMPT = """You are a precise medical OCR engine for Indian hospital documents.
Extract ALL visible text from the image, preserving the original layout and structure as closely as possible.

EXTRACTION RULES:
1. Extract ALL printed and handwritten text accurately.
2. Read dates, medication names, dosages, and patient details carefully.
3. For tables (like medications), present each row clearly.
4. If some handwriting is uncertain, append "(unclear)" to your best guess.
5. Do NOT try to interpret or diagnose. Simply copy the text exactly as it appears.
6. If the image is entirely blank, blurry, or contains no readable text, output the exact word "BLANK_PAGE" and stop generating immediately.
7. Output raw text (markdown formatting is fine for headers and tables). Do not enforce any JSON schema.
8. Do not give any character more than 10 times repeatedly (like there may be '............') we dont need that.
"""


# ═══════════════════════════════════════════════════════════════════
# Two-phase step 2: LLM structures raw text into JSON
# ═══════════════════════════════════════════════════════════════════

_SCHEMA_DESCRIPTION = """{
  "patient_info": {
    "name": "string or null",
    "uhid": "string or null",
    "age": "integer or null",
    "sex": "string or null",
    "doctor_name": "string or null",
    "referred_by": "string or null",
    "facility_name": "string or null",
    "bill_date": "string or null — DD-Mon-YYYY",
    "prescription_no": "string or null"
  },
  "vitals": {
    "bp_systolic": "integer or null",
    "bp_diastolic": "integer or null",
    "spo2": "integer or null",
    "pulse_rate": "integer or null",
    "weight": "float or null"
  },
  "clinical": {
    "physical_examination": "string or null",
    "recent_investigation": "string or null",
    "lifestyle_advice": ["string", "..."],
    "next_visit_date": "string or null — DD-Mon-YYYY"
  },
  "medications": [
    {
      "sr_no": "integer or null",
      "drug_name": "string — name of the drug",
      "route": "string or null — e.g. 'ORAL'",
      "dose": "string or null — e.g. '1 Tab'",
      "frequency": "string or null — e.g. 'Once Daily (OD)', 'BD (TWICE DAILY)'",
      "duration_days": "integer or null — number of days",
      "remarks": "string or null — timing/instructions"
    }
  ],
  "signed_by": "string or null",
  "source_type": "string or null — 'typed', 'handwritten', or 'mixed'",
  "confidence_scores": "object or null — mapping field paths to 0.0-1.0 floats"
}"""


def build_structuring_prompt(ocr_text: str) -> str:
    """Build the prompt for phase-2: raw OCR text → structured JSON."""
    return f"""You are a precise medical document data extractor. Given the following OCR-extracted text from a medical record/prescription, extract ALL available information into a structured JSON object.

IMPORTANT RULES:
1. Output ONLY valid JSON — no markdown, no code fences, no explanations.
2. Use null for any field that is not present in the text.
3. Extract ALL medications into the medications array, preserving serial numbers.
4. Keep values exactly as they appear in the source text (do not convert units or reformat dates).
5. For lifestyle_advice, put each advice item as a separate string in the array.
6. If vitals section exists, extract each vital sign value.
7. Preserve the "confidence_scores", "signed_by", and "source_type" fields exactly as they exist in the OCR source.

OUTPUT JSON SCHEMA:
{_SCHEMA_DESCRIPTION}

--- OCR TEXT START ---
{ocr_text}
--- OCR TEXT END ---

Output the JSON now:"""
