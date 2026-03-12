import React, { useCallback, useEffect, useState } from 'react'
import html2pdf from 'html2pdf.js'

/**
 * A hidden template used for PDF export.
 * This component is rendered off-screen and its DOM is captured by html2pdf.
 */
const PdfExportTemplate = ({ data }) => {
    const [isExporting, setIsExporting] = useState(false)

    useEffect(() => {
        const handleExport = () => {
            if (!data) return
            
            const element = document.getElementById('pdf-export-content')
            if (!element) return

            setIsExporting(true)
            
            const opt = {
                margin: [10, 10, 10, 10],
                filename: `Medical_Record_${data.patient_name || 'Export'}.pdf`,
                image: { type: 'jpeg', quality: 0.98 },
                html2canvas: { 
                    scale: 2, 
                    useCORS: true,
                    logging: false,
                    letterRendering: true
                },
                jsPDF: { unit: 'mm', format: 'a4', orientation: 'portrait' }
            }

            // Small delay to ensure the hidden element is "ready" in the DOM if it was just rendered
            setTimeout(() => {
                html2pdf().set(opt).from(element).save().then(() => {
                    setIsExporting(false)
                }).catch(err => {
                    console.error('PDF Export Error:', err)
                    setIsExporting(false)
                })
            }, 500)
        }

        window.addEventListener('generate-pdf-export', handleExport)
        return () => window.removeEventListener('generate-pdf-export', handleExport)
    }, [data])

    if (!data) return null

    const v = data.vitals || {}
    const meds = data.medications || []
    const advice = data.lifestyle_advise || []

    return (
        <div style={{ 
            position: 'absolute', 
            left: '-9999px', 
            top: 0,
            width: '210mm', // A4 width
            backgroundColor: '#ffffff'
        }}>
            <div id="pdf-export-content" style={{ 
                padding: '40px',
                fontFamily: 'Helvetica, Arial, sans-serif',
                color: '#333',
                lineHeight: '1.5'
            }}>
                {/* Header */}
                <div style={{ 
                    borderBottom: '2px solid #5f9ea0', 
                    paddingBottom: '10px', 
                    marginBottom: '20px',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'flex-end'
                }}>
                    <div>
                        <h1 style={{ margin: 0, color: '#5f9ea0', fontSize: '32px' }}>TRUST</h1>
                        <div style={{ letterSpacing: '4px', fontSize: '12px', color: '#777' }}>HEALTHCARE</div>
                    </div>
                </div>

                <h2 style={{ textAlign: 'center', color: '#333', marginBottom: '30px' }}>OP Medical Record</h2>

                {/* Patient Info Grid */}
                <div style={{ 
                    display: 'grid', 
                    gridTemplateColumns: '1fr 1fr', 
                    gap: '10px 40px',
                    marginBottom: '30px',
                    fontSize: '14px'
                }}>
                    <div><strong>Patient Name:</strong> {data.patient_name || 'N/A'}</div>
                    <div><strong>UHID:</strong> {data.uhid || 'N/A'}</div>
                    <div><strong>Prescription No:</strong> {data.prescription_no || 'N/A'}</div>
                    <div><strong>Age / Sex:</strong> {data.age_sex || 'N/A'}</div>
                    <div><strong>Doctor Name:</strong> {data.doctor_name || 'N/A'}</div>
                    <div><strong>Referred By:</strong> {data.referred_by || 'N/A'}</div>
                    <div><strong>Facility:</strong> {data.facility_name || 'N/A'}</div>
                    <div><strong>Bill Date:</strong> {data.bill_date || 'N/A'}</div>
                    <div style={{ gridColumn: 'span 2' }}><strong>Address:</strong> {data.address || 'N/A'}</div>
                </div>

                <hr style={{ border: 'none', borderTop: '1px solid #eee', marginBottom: '20px' }} />

                {/* Vitals */}
                <h3 style={{ borderBottom: '1px solid #eee', paddingBottom: '5px' }}>Vitals</h3>
                <table style={{ width: '100%', borderCollapse: 'collapse', marginBottom: '30px', fontSize: '13px' }}>
                    <thead>
                        <tr style={{ backgroundColor: '#f9f9f9' }}>
                            <th style={{ border: '1px solid #eee', padding: '8px', textAlign: 'left' }}>Vital</th>
                            <th style={{ border: '1px solid #eee', padding: '8px', textAlign: 'center' }}>Value</th>
                            <th style={{ border: '1px solid #eee', padding: '8px', textAlign: 'left' }}>Vital</th>
                            <th style={{ border: '1px solid #eee', padding: '8px', textAlign: 'center' }}>Value</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td style={{ border: '1px solid #eee', padding: '8px' }}>Blood Pressure (mmHg)</td>
                            <td style={{ border: '1px solid #eee', padding: '8px', textAlign: 'center' }}>{v.systolic_bp || '—'}</td>
                            <td style={{ border: '1px solid #eee', padding: '8px' }}>SpO₂ (%)</td>
                            <td style={{ border: '1px solid #eee', padding: '8px', textAlign: 'center' }}>{v.spo2 || '—'}</td>
                        </tr>
                        <tr>
                            <td style={{ border: '1px solid #eee', padding: '8px' }}>Pulse Rate (/min)</td>
                            <td style={{ border: '1px solid #eee', padding: '8px', textAlign: 'center' }}>{v.pulse_rate || '—'}</td>
                            <td style={{ border: '1px solid #eee', padding: '8px' }}>Weight (Kg)</td>
                            <td style={{ border: '1px solid #eee', padding: '8px', textAlign: 'center' }}>{v.weight || '—'}</td>
                        </tr>
                        <tr>
                            <td style={{ border: '1px solid #eee', padding: '8px' }}>Temperature (°F)</td>
                            <td style={{ border: '1px solid #eee', padding: '8px', textAlign: 'center' }}>{v.temperature || '—'}</td>
                            <td style={{ border: '1px solid #eee', padding: '8px' }}></td>
                            <td style={{ border: '1px solid #eee', padding: '8px', textAlign: 'center' }}></td>
                        </tr>
                    </tbody>
                </table>

                {/* Clinical Notes */}
                {data.physical_examination && (
                    <div style={{ marginBottom: '20px' }}>
                        <h3 style={{ borderBottom: '1px solid #eee', paddingBottom: '5px' }}>Physical Examination</h3>
                        <p style={{ fontSize: '14px', whiteSpace: 'pre-wrap' }}>{data.physical_examination}</p>
                    </div>
                )}

                {data.recent_investigation && (
                    <div style={{ marginBottom: '20px' }}>
                        <h3 style={{ borderBottom: '1px solid #eee', paddingBottom: '5px' }}>Recent Investigation</h3>
                        <p style={{ fontSize: '14px', whiteSpace: 'pre-wrap' }}>{data.recent_investigation}</p>
                    </div>
                )}

                {advice.length > 0 && (
                    <div style={{ marginBottom: '20px' }}>
                        <h3 style={{ borderBottom: '1px solid #eee', paddingBottom: '5px' }}>Lifestyle Advice</h3>
                        <ul style={{ fontSize: '14px' }}>
                            {advice.map((item, i) => <li key={i}>{item}</li>)}
                        </ul>
                    </div>
                )}

                {data.next_visit_date && (
                    <div style={{ marginBottom: '20px' }}>
                        <h3 style={{ borderBottom: '1px solid #eee', paddingBottom: '5px' }}>Next Visit</h3>
                        <p style={{ fontSize: '14px' }}><strong>Date:</strong> {data.next_visit_date}</p>
                    </div>
                )}

                {/* Medication Table */}
                {meds.length > 0 && (
                    <div style={{ marginBottom: '40px' }}>
                        <h3 style={{ borderBottom: '1px solid #eee', paddingBottom: '5px' }}>Medications</h3>
                        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '12px' }}>
                            <thead>
                                <tr style={{ backgroundColor: '#f9f9f9' }}>
                                    <th style={{ border: '1px solid #eee', padding: '8px' }}>Sr.</th>
                                    <th style={{ border: '1px solid #eee', padding: '8px' }}>Drug Name</th>
                                    <th style={{ border: '1px solid #eee', padding: '8px' }}>Route</th>
                                    <th style={{ border: '1px solid #eee', padding: '8px' }}>Dose</th>
                                    <th style={{ border: '1px solid #eee', padding: '8px' }}>Frequency</th>
                                    <th style={{ border: '1px solid #eee', padding: '8px' }}>Duration</th>
                                    <th style={{ border: '1px solid #eee', padding: '8px' }}>Remarks</th>
                                </tr>
                            </thead>
                            <tbody>
                                {meds.map((med, i) => (
                                    <tr key={i}>
                                        <td style={{ border: '1px solid #eee', padding: '8px', textAlign: 'center' }}>{med.sr || i + 1}</td>
                                        <td style={{ border: '1px solid #eee', padding: '8px' }}><strong>{med.drug_name}</strong></td>
                                        <td style={{ border: '1px solid #eee', padding: '8px' }}>{med.route}</td>
                                        <td style={{ border: '1px solid #eee', padding: '8px' }}>{med.dose}</td>
                                        <td style={{ border: '1px solid #eee', padding: '8px' }}>{med.frequency}</td>
                                        <td style={{ border: '1px solid #eee', padding: '8px' }}>{med.duration}</td>
                                        <td style={{ border: '1px solid #eee', padding: '8px' }}>{med.remarks}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}

                <div style={{ marginTop: '60px', display: 'flex', justifyContent: 'space-between' }}>
                    <div style={{ fontSize: '12px', color: '#999' }}>
                        Generated on {new Date().toLocaleDateString()}
                    </div>
                    <div style={{ textAlign: 'center' }}>
                        <div style={{ borderBottom: '1px solid #333', width: '200px', marginBottom: '5px' }}></div>
                        <div style={{ fontSize: '14px', fontWeight: 'bold' }}>Dr. {data.doctor_name || 'Signature'}</div>
                    </div>
                </div>

                <div style={{ 
                    position: 'absolute',
                    bottom: '40px',
                    left: 0,
                    right: 0,
                    textAlign: 'center',
                    fontSize: '10px',
                    color: '#aaa',
                    fontStyle: 'italic'
                }}>
                    This is a computer Generated Prescription. No Doctor Signature Required.
                </div>
            </div>
        </div>
    )
}

export default PdfExportTemplate
