from services.pdf_generator import generate_medical_pdf
import os

mock_data = {
    "patient_name": "Test Patient",
    "uhid": "123456",
    "prescription_no": "P-789",
    "age_sex": "30/M",
    "doctor_name": "Dr. Test",
    "vitals": {
        "systolic_bp": "120/80",
        "spo2": "98",
        "pulse_rate": "72"
    },
    "medications": [
        {"sr": 1, "drug_name": "Test Drug", "dose": "500mg", "frequency": "1-0-1"}
    ],
    "remarks": "Special char test: \u2192 \u00b0"
}

try:
    print("Generating PDF...")
    pdf_bytes = generate_medical_pdf(mock_data)
    print(f"Success! PDF size: {len(pdf_bytes)} bytes")
    
    with open("test_output.pdf", "wb") as f:
        f.write(pdf_bytes)
    print("Saved to test_output.pdf")
    
    # Check for PDF header
    if pdf_bytes.startswith(b'%PDF-'):
        print("PDF Header found.")
    else:
        print("ERROR: Invalid PDF Header!")
        print(f"Start of content: {pdf_bytes[:50]}")

except Exception as e:
    print(f"FAILED with error: {e}")
    import traceback
    traceback.print_exc()
