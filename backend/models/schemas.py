"""
Pydantic models for structured medical record data extraction.
"""

from __future__ import annotations
from pydantic import BaseModel, Field


class MedicationEntry(BaseModel):
    """A single row from the medication/prescription table."""
    sr: int | None = Field(None, description="Serial number")
    drug_name: str = Field(..., description="Name of the drug/medicine")
    route: str | None = Field(None, description="Route of administration, e.g. ORAL")
    dose: str | None = Field(None, description="Dosage, e.g. 1 Tab")
    frequency: str | None = Field(None, description="How often, e.g. Once Daily (OD), BD (TWICE DAILY)")
    duration: str | None = Field(None, description="Duration, e.g. For 90 days")
    remarks: str | None = Field(None, description="Timing or special instructions, e.g. 8AM-8PM AFTER FOOD")


class Vitals(BaseModel):
    """Patient vital signs."""
    systolic_bp: str | None = Field(None, description="Blood pressure, e.g. 110/80")
    diastolic_bp: str | None = Field(None, description="Diastolic BP if listed separately")
    spo2: str | None = Field(None, description="SpO2 percentage, e.g. 97")
    pulse_rate: str | None = Field(None, description="Pulse rate per minute, e.g. 104")
    weight: str | None = Field(None, description="Weight in kg, e.g. 64.0")
    temperature: str | None = Field(None, description="Temperature if available")


class MedicalRecord(BaseModel):
    """
    Structured representation of an OP Medical Record / Prescription.
    All fields are optional to handle partial extractions gracefully.
    """
    # --- Patient Info ---
    patient_name: str | None = Field(None, description="Full name of the patient")
    uhid: str | None = Field(None, description="Unique Health ID / Hospital ID")
    prescription_no: str | None = Field(None, description="Prescription or OP number")
    age_sex: str | None = Field(None, description="Age and sex, e.g. 63 Year(s) / Female")
    doctor_name: str | None = Field(None, description="Attending doctor's name")
    referred_by: str | None = Field(None, description="Referring doctor or source")
    facility_name: str | None = Field(None, description="Hospital / Clinic name")
    bill_date: str | None = Field(None, description="Date of the bill/visit, e.g. 24-Feb-2026")
    address: str | None = Field(None, description="Patient's address")

    # --- Clinical Data ---
    vitals: Vitals | None = Field(None, description="Vital signs")
    physical_examination: str | None = Field(None, description="Physical examination findings")
    lifestyle_advise: list[str] = Field(default_factory=list, description="Lifestyle advice items")
    next_visit_date: str | None = Field(None, description="Date of next scheduled visit")
    recent_investigation: str | None = Field(None, description="Recent investigations and their results")

    # --- Medication ---
    medications: list[MedicationEntry] = Field(default_factory=list, description="List of prescribed medications")

    # --- Metadata ---
    signed_by: str | None = Field(None, description="Name of the person who signed the document")
    source_type: str | None = Field(None, description="Type of document, e.g. printed, handwritten, mixed")
    confidence_scores: dict[str, float | None] | None = Field(default_factory=dict, description="Confidence scores (0.0-1.0) for each extracted field key")
