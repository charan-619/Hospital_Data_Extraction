from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.units import cm
import io
from datetime import datetime

def sanitize_text(text: str) -> str:
    """Sanitize text for ReportLab's standard fonts (which are typically Latin-1 based)."""
    if not text:
        return ""
    
    replacements = {
        "\u2192": "->",
        "\u2190": "<-",
        "\u00b0": "deg",
        "\u2013": "-",
        "\u2014": "--",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "*",
        "\u2026": "...",
    }
    
    for char, replacement in replacements.items():
        text = text.replace(char, replacement)
        
    return text

def generate_medical_pdf(data: dict) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    
    styles = getSampleStyleSheet()
    
    # Custom Styles
    title_style = ParagraphStyle(
        'TitleStyle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.cadetblue,
        alignment=0, # Left
        spaceAfter=2
    )
    
    subtitle_style = ParagraphStyle(
        'SubtitleStyle',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.gray,
        alignment=0,
        letterSpacing=2,
        spaceAfter=10
    )
    
    heading_style = ParagraphStyle(
        'HeadingStyle',
        parent=styles['Heading2'],
        fontSize=16,
        alignment=1, # Center
        spaceAfter=10
    )
    
    label_style = ParagraphStyle(
        'LabelStyle',
        parent=styles['Normal'],
        fontSize=10,
        fontName='Helvetica-Bold'
    )
    
    value_style = ParagraphStyle(
        'ValueStyle',
        parent=styles['Normal'],
        fontSize=10,
        fontName='Helvetica'
    )
    
    section_title_style = ParagraphStyle(
        'SectionTitleStyle',
        parent=styles['Heading3'],
        fontSize=11,
        fontName='Helvetica-Bold',
        spaceBefore=10,
        spaceAfter=5,
        underlineWidth=0.5
    )

    elements = []

    # --- Header ---
    elements.append(Paragraph("TRUST", title_style))
    elements.append(Paragraph("H E A L T H C A R E", subtitle_style))
    elements.append(HRFlowable(width="100%", thickness=1, color=colors.black))
    elements.append(Spacer(1, 15))

    # --- Title ---
    elements.append(Paragraph("OP Medical Record", heading_style))
    elements.append(Spacer(1, 10))

    # --- Patient Info Grid ---
    def get_val(key, default='', dict_src=None):
        src = dict_src if dict_src is not None else data
        v = src.get(key, default)
        return sanitize_text(str(v)) if v is not None else default

    patient_grid_data = [
        [Paragraph("Patient Name", label_style), Paragraph(f": {get_val('patient_name')}", value_style),
         Paragraph("UHID", label_style), Paragraph(f": {get_val('uhid')}", value_style)],
        [Paragraph("Prescription No", label_style), Paragraph(f": {get_val('prescription_no')}", value_style),
         Paragraph("Age/Sex", label_style), Paragraph(f": {get_val('age_sex')}", value_style)],
        [Paragraph("Doctor Name", label_style), Paragraph(f": {get_val('doctor_name')}", value_style),
         Paragraph("Referred By", label_style), Paragraph(f": {get_val('referred_by')}", value_style)],
        [Paragraph("Facility Name", label_style), Paragraph(f": {get_val('facility_name')}", value_style),
         Paragraph("Bill Date", label_style), Paragraph(f": {get_val('bill_date')}", value_style)],
    ]

    t = Table(patient_grid_data, colWidths=[3*cm, 6*cm, 3*cm, 6*cm])
    t.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))
    elements.append(t)
    
    # Address
    address_data = [[Paragraph("Address", label_style), Paragraph(f": {get_val('address')}", value_style)]]
    t_address = Table(address_data, colWidths=[3*cm, 15*cm])
    t_address.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
    ]))
    elements.append(t_address)
    
    elements.append(Spacer(1, 10))
    elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.black))
    elements.append(Spacer(1, 15))

    # --- Vitals ---
    v = data.get('vitals', {})
    elements.append(Paragraph("<u>Vitals</u>", section_title_style))
    
    vitals_grid = [
        [Paragraph("<b>Vitals</b>", value_style), Paragraph("<b>Value</b>", value_style), 
         Paragraph("<b>Vitals</b>", value_style), Paragraph("<b>Value</b>", value_style), 
         Paragraph("<b>Vitals</b>", value_style), Paragraph("<b>Value</b>", value_style)],
        [Paragraph("Systolic BP (mmHg)", value_style), Paragraph(get_val('systolic_bp', dict_src=v), value_style),
         Paragraph("SPO2 (%)", value_style), Paragraph(get_val('spo2', dict_src=v), value_style),
         Paragraph("Pulse Rate (/min)", value_style), Paragraph(get_val('pulse_rate', dict_src=v), value_style)],
        [Paragraph("Weight (Kg)", value_style), Paragraph(get_val('weight', dict_src=v), value_style),
         Paragraph("Temperature (F)", value_style), Paragraph(get_val('temperature', dict_src=v), value_style),
         "", ""]
    ]

    vt = Table(vitals_grid, colWidths=[4*cm, 2*cm, 4*cm, 2*cm, 4*cm, 2*cm])
    vt.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BACKGROUND', (0, 0), (-1, 0), colors.whitesmoke),
    ]))
    elements.append(vt)
    elements.append(Spacer(1, 15))

    # --- Sections ---
    def add_section(title, content):
        if content:
            elements.append(Paragraph(f"<u>{title}</u>", section_title_style))
            elements.append(Paragraph(sanitize_text(str(content)), value_style))
            elements.append(Spacer(1, 8))

    add_section("Physical Examination", data.get('physical_examination'))
    add_section("Recent Investigation", data.get('recent_investigation'))
    
    # --- Lifestyle Advice ---
    advices = data.get('lifestyle_advise', [])
    if advices:
        elements.append(Paragraph("<u>Lifestyle Advice</u>", section_title_style))
        for i, adv in enumerate(advices):
            elements.append(Paragraph(f"{i+1}. {sanitize_text(str(adv))}", value_style))
        elements.append(Spacer(1, 8))

    add_section("Next Visit Date", data.get('next_visit_date'))

    # --- Medications ---
    meds = data.get('medications', [])
    if meds:
        elements.append(Paragraph("<u>Medication</u>", section_title_style))
        med_header = [["Sr.", "Drug Name", "Route", "Dose", "Frequency", "Duration", "Remarks"]]
        med_data = med_header
        for i, m in enumerate(meds):
            med_data.append([
                str(m.get('sr', i+1)),
                Paragraph(sanitize_text(str(m.get('drug_name', ''))), value_style),
                sanitize_text(str(m.get('route', ''))),
                sanitize_text(str(m.get('dose', ''))),
                Paragraph(sanitize_text(str(m.get('frequency', ''))), value_style),
                sanitize_text(str(m.get('duration', ''))),
                Paragraph(sanitize_text(str(m.get('remarks', ''))), value_style)
            ])

        mt = Table(med_data, colWidths=[1*cm, 4.5*cm, 2*cm, 2*cm, 3*cm, 2.5*cm, 3.5*cm])
        mt.setStyle(TableStyle([
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('BACKGROUND', (0, 0), (-1, 0), colors.whitesmoke),
        ]))
        elements.append(mt)

    elements.append(Spacer(1, 25))
    elements.append(Paragraph(f"<b>Signed by: {get_val('signed_by', '____________________')}</b>", value_style))

    # --- Footer helper ---
    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont('Helvetica-Oblique', 8)
        canvas.setStrokeColor(colors.lightgrey)
        canvas.drawCentredString(A4[0]/2, 1*cm, "This is a computer Generated Prescription. No Doctor Signature Required.")
        canvas.restoreState()

    doc.build(elements, onFirstPage=footer, onLaterPages=footer)
    
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
