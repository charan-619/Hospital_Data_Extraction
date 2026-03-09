import React from 'react'
import {
    User, Hash, Calendar, MapPin, Stethoscope, Activity,
    Heart, Wind, Weight, Thermometer, ClipboardList,
    Lightbulb, CalendarCheck, FlaskConical, Pill
} from 'lucide-react'

/**
 * Renders structured medical record data as organized, visually rich cards.
 */
export default function StructuredView({ data }) {
    if (!data) return null

    // Combine age and sex for display
    let ageSexDisplay = data.age_sex || ''

    const patientFields = [
        { label: 'Patient Name', value: data.patient_name, icon: User },
        { label: 'UHID', value: data.uhid, icon: Hash },
        { label: 'Prescription No', value: data.prescription_no, icon: Hash },
        { label: 'Age / Sex', value: ageSexDisplay, icon: User },
        { label: 'Doctor Name', value: data.doctor_name, icon: Stethoscope },
        { label: 'Referred By', value: data.referred_by, icon: User },
        { label: 'Facility', value: data.facility_name, icon: MapPin },
        { label: 'Bill Date', value: data.bill_date, icon: Calendar },
    ]

    const v = data.vitals || {}
    let bpDisplay = null
    if (v.bp_systolic && v.bp_diastolic) bpDisplay = `${v.bp_systolic}/${v.bp_diastolic}`
    else if (v.bp_systolic) bpDisplay = String(v.bp_systolic)
    else if (v.systolic_bp) bpDisplay = v.systolic_bp // fallback for old schema

    const vitalItems = [
        { label: 'Blood Pressure', value: bpDisplay, unit: 'mmHg', icon: Heart, color: '#ff6b6b' },
        { label: 'SpO₂', value: v.spo2, unit: '%', icon: Wind, color: '#74b9ff' },
        { label: 'Pulse Rate', value: v.pulse_rate, unit: '/min', icon: Activity, color: '#55efc4' },
        { label: 'Weight', value: v.weight, unit: 'Kg', icon: Weight, color: '#ffeaa7' },
        { label: 'Temperature', value: v.temperature, unit: '°F', icon: Thermometer, color: '#fd79a8' },
    ].filter(item => item.value)

    // Ensure array for mapping
    const adviceList = Array.isArray(data.lifestyle_advise) ? data.lifestyle_advise : []
    const medicationsList = Array.isArray(data.medications) ? data.medications : []

    return (
        <div className="structured-view">
            {/* ── Patient Information ── */}
            <div className="sv-card">
                <div className="sv-card-header">
                    <User size={16} />
                    <h3>Patient Information</h3>
                </div>
                <div className="sv-info-grid">
                    {patientFields
                        .filter(f => f.value)
                        .map((field, i) => {
                            const Icon = field.icon
                            return (
                                <div key={i} className="sv-info-item">
                                    <div className="sv-info-label">
                                        <Icon size={12} />
                                        {field.label}
                                    </div>

                                    <div className="sv-info-value">{field.value}</div>
                                </div>
                            )
                        })}
                </div>
                {data.address && (
                    <div className="sv-address">
                        <div className="sv-info-label"><MapPin size={12} /> Address</div>
                        <div className="sv-info-value">{data.address}</div>
                    </div>
                )}
            </div>

            {/* ── Vitals ── */}
            {vitalItems.length > 0 && (
                <div className="sv-card">
                    <div className="sv-card-header">
                        <Activity size={16} />
                        <h3>Vitals</h3>
                    </div>
                    <div className="sv-vitals-grid">
                        {vitalItems.map((vital, i) => {
                            const Icon = vital.icon
                            return (
                                <div key={i} className="sv-vital-box" style={{ '--vital-color': vital.color }}>
                                    <div className="sv-vital-icon">
                                        <Icon size={18} />
                                    </div>
                                    <div className="sv-vital-value">{vital.value}</div>
                                    <div className="sv-vital-unit">{vital.unit}</div>
                                    <div className="sv-vital-label">{vital.label}</div>
                                </div>
                            )
                        })}
                    </div>
                </div>
            )}

            {/* ── Clinical Notes ── */}
            {(data.physical_examination || adviceList.length > 0 || data.next_visit_date || data.recent_investigation) && (
                <div className="sv-card">
                    <div className="sv-card-header">
                        <ClipboardList size={16} />
                        <h3>Clinical Notes</h3>
                    </div>
                    <div className="sv-notes-grid">
                        {data.physical_examination && (
                            <div className="sv-note-block">
                                <div className="sv-note-title">
                                    <Stethoscope size={13} /> Physical Examination
                                </div>
                                <div className="sv-note-content">{data.physical_examination}</div>
                            </div>
                        )}
                        {data.recent_investigation && (
                            <div className="sv-note-block">
                                <div className="sv-note-title">
                                    <FlaskConical size={13} /> Recent Investigation
                                </div>
                                <div className="sv-note-content">{data.recent_investigation}</div>
                            </div>
                        )}
                        {adviceList.length > 0 && (
                            <div className="sv-note-block">
                                <div className="sv-note-title">
                                    <Lightbulb size={13} /> Lifestyle Advice
                                </div>
                                <ul className="sv-advice-list">
                                    {adviceList.map((item, i) => (
                                        <li key={i}>{item}</li>
                                    ))}
                                </ul>
                            </div>
                        )}
                        {data.next_visit_date && (
                            <div className="sv-note-block sv-next-visit">
                                <div className="sv-note-title">
                                    <CalendarCheck size={13} /> Next Visit
                                </div>
                                <div className="sv-note-content sv-date-highlight">
                                    {data.next_visit_date}
                                </div>
                            </div>
                        )}
                    </div>
                </div>
            )}

            {/* ── Medication Table ── */}
            {medicationsList.length > 0 && (
                <div className="sv-card">
                    <div className="sv-card-header">
                        <Pill size={16} />
                        <h3>Medication</h3>
                        <span className="sv-badge">{data.medications.length} drugs</span>
                    </div>
                    <div className="sv-table-wrapper">
                        <table className="sv-med-table">
                            <thead>
                                <tr>
                                    <th>Sr.</th>
                                    <th>Drug Name</th>
                                    <th>Route</th>
                                    <th>Dose</th>
                                    <th>Frequency</th>
                                    <th>Duration</th>
                                    <th>Remarks</th>
                                </tr>
                            </thead>
                            <tbody>
                                {data.medications.map((med, i) => (
                                    <tr key={i}>
                                        <td className="sv-td-center">{med.sr ?? i + 1}</td>
                                        <td className="sv-td-drug">{med.drug_name}</td>
                                        <td>{med.route || '—'}</td>
                                        <td>{med.dose || '—'}</td>
                                        <td>{med.frequency || '—'}</td>
                                        <td>{med.duration || '—'}</td>
                                        <td className="sv-td-remarks">{med.remarks || '—'}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                </div>
            )}
        </div>
    )
}